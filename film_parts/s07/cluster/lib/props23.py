"""render script"""
from s23 import *
from s23 import _mat,_attr
import numpy as np,zlib,base64
from mathutils.bvhtree import BVHTree
MM=.001
class Prop:
    def pt(s,x,y,z=0):bpy.context.view_layer.update();return s.root.matrix_world@V((x*MM,y*MM,z*MM))
    def lcd(s,pairs):
        for o in(s.disp,s.keys):prop(o,'lcd',pairs,'LINEAR')
        return s
    def lid(s,pairs):
        for f,a in pairs:s.hinge.rotation_euler=(0,-math.radians(a),0);s.hinge.keyframe_insert('rotation_euler',frame=f)
        return s
    def dry(s,pairs):
        pairs=sorted(pairs);at=lambda f:catmull([(a,float(b)) for a,b in pairs],f) if len(pairs)>1 else pairs[0][1]
        for f in sorted(set(range(pairs[0][0],pairs[-1][0]+1,3))|{pairs[-1][0]}):
            v=max(0,min(1,at(f)))
            for o in s.film:o['dry']=v;o.keyframe_insert('["dry"]',frame=f)
            for i,k in enumerate(s.bins):k.value=sm(((1-v)*1.12-(i+.2)/len(s.bins))*5);k.keyframe_insert('value',frame=f)
        return s

class _B:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.m=[];s.e=[]
    def loft(s,rings,mat=0,cap0=False,cap1=True,edge=None,mats=None):
        n=len(rings[0]);b=len(s.v)
        for i,r in enumerate(rings):s.v+=[tuple(p) for p in r];s.e+=[edge[i] if edge else 0]*n
        for i in range(len(rings)-1):
            for j in range(n):k=(j+1)%n;s.f.append((b+i*n+j,b+i*n+k,b+(i+1)*n+k,b+(i+1)*n+j));s.m.append(mats[i] if mats else mat)
        if cap1:s.f.append(tuple(b+(len(rings)-1)*n+j for j in range(n)));s.m.append(mats[-1] if mats else mat)
        if cap0:s.f.append(tuple(b+j for j in reversed(range(n))));s.m.append(mats[0] if mats else mat)
    def make(s,name,mats,root,smooth=True):
        me=D.meshes.new(name);me.from_pydata([(x*MM,y*MM,z*MM) for x,y,z in s.v],[],s.f);me.polygons.foreach_set('material_index',s.m);me.polygons.foreach_set('use_smooth',[smooth]*len(s.f))
        for m in mats:me.materials.append(m)
        a=me.attributes.new('edge','FLOAT','POINT');a.data.foreach_set('value',s.e);return link(D.objects.new(name,me),root)
def _rr(w,h,r,cx=0,cy=0,z=0,n=10,inset=0):
    """render script"""
    w,h,r=w/2-inset,h/2-inset,max(.02,r-inset);P=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for i in range(n+1):a=math.radians(a0+90*i/n);P.append((cx+sx*(w-r)+r*math.cos(a),cy+sy*(h-r)+r*math.sin(a),z))
    return P
def _circ(r,cx,cy,z,n=48):return [(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n),z) for i in range(n)]
def _text(items,mat,root,name,zf):
    """render script"""
    vs=[];fs=[];f=next((f for f in D.fonts if f.get('src')=='NotoSansSC-Bold.otf'),None)
    if not f:f=D.fonts.load(os.path.join(FONTS,'NotoSansSC-Bold.otf'));f['src']='NotoSansSC-Bold.otf';f.pack()
    for tx,cx,cy,sz in items:
        c=D.curves.new('t','FONT');c.body=tx;c.font=f;c.size=sz;c.resolution_u=5;o=link(D.objects.new('t',c));bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);D.curves.remove(c)
        X=[v.co.x for v in me.vertices];Y=[v.co.y for v in me.vertices];mx,my=(min(X)+max(X))/2,(min(Y)+max(Y))/2;b=len(vs)
        for v in me.vertices:x,y=v.co.x-mx+cx,v.co.y-my+cy;vs.append((x*MM,y*MM,(zf(x,y)+.03)*MM))
        fs+=[tuple(b+i for i in p.vertices) for p in me.polygons];D.meshes.remove(me)
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(mat);return link(D.objects.new(name,me),root)

class _N:
    def __init__(s,name):s.m,s.t,s.N,s.L=_mat(name);s.tc=s.N('ShaderNodeTexCoord').outputs['Object']
    def put(s,sock,q):
        if isinstance(q,(int,float,tuple)):sock.default_value=q
        elif q is not None:s.L(q,sock)
    def ma(s,op,a,b=None,c=None,clamp=False):
        n=s.N('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,q in enumerate((a,b,c)):s.put(n.inputs[i],q)
        return n.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        n=s.N('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
        for i,q in enumerate((x,a,b,c,d)):s.put(n.inputs[i],q)
        return n.outputs[0]
    def map(s,loc=(0,0,0),rot=(0,0,0),sc=(1,1,1)):
        n=s.N('ShaderNodeMapping');s.L(s.tc,n.inputs[0]);n.inputs[1].default_value=loc;n.inputs[2].default_value=rot;n.inputs[3].default_value=sc;return n.outputs[0]
    def noise(s,scale,detail=3,vec=None,dist=0):
        n=s.N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Distortion'].default_value=dist;s.L(vec or s.tc,n.inputs['Vector']);return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N('ShaderNodeMix');n.data_type='RGBA';s.put(n.inputs['Factor'],f);s.put(n.inputs[6],a if not isinstance(a,tuple) else (*a[:3],1));s.put(n.inputs[7],b if not isinstance(b,tuple) else (*b[:3],1));return n.outputs[2]
    def bump(s,h,dist,strength=1.,prev=None):
        n=s.N('ShaderNodeBump');n.inputs['Distance'].default_value=dist;n.inputs['Strength'].default_value=strength;s.L(h,n.inputs['Height'])
        if prev:s.L(prev,n.inputs['Normal'])
        return n.outputs[0]
    def xyz(s):n=s.N('ShaderNodeSeparateXYZ');s.L(s.tc,n.inputs[0]);return n.outputs
    def vattr(s,name):a=s.N('ShaderNodeAttribute');a.attribute_name=name;return a.outputs['Fac']
    def scratches(s,scale=90,seed=0,thin=.012):
        """render script"""
        r=None
        for i,a in enumerate((.3,1.25,2.2,2.75)):
            vec=s.map((seed+i*.37,.1*i,0),(0,0,a),(1,.035,1));n=s.noise(scale*7,1,vec);l=s.ma('LESS_THAN',s.ma('ABSOLUTE',s.ma('SUBTRACT',n,.5)),thin);g=s.ma('GREATER_THAN',s.noise(scale*.9,1,s.map((i*.11+seed,0,0))),.56);l=s.ma('MULTIPLY',l,g);r=l if r is None else s.ma('MAXIMUM',r,l)
        return r
    def smudge(s,cx,cy,rx,ry,ang,ridge=.00042):
        """render script"""
        n=s.N('ShaderNodeVectorRotate');n.rotation_type='Z_AXIS';s.L(s.tc,n.inputs['Vector']);n.inputs['Center'].default_value=(cx*MM,cy*MM,0);n.inputs['Angle'].default_value=ang;q=s.N('ShaderNodeSeparateXYZ');s.L(n.outputs[0],q.inputs[0])
        x=s.ma('SUBTRACT',q.outputs[0],cx*MM);y=s.ma('SUBTRACT',q.outputs[1],cy*MM);e=s.ma('SQRT',s.ma('ADD',s.ma('POWER',s.ma('DIVIDE',x,rx*MM),2),s.ma('POWER',s.ma('DIVIDE',y,ry*MM),2)))
        wob=s.ma('MULTIPLY',s.ma('SUBTRACT',s.noise(260,2),.5),.0016);rad=s.ma('SQRT',s.ma('ADD',s.ma('POWER',s.ma('MULTIPLY',x,1.0),2),s.ma('POWER',s.ma('MULTIPLY',s.ma('ADD',y,ry*.35*MM),.72),2)))
        rid=s.ma('MULTIPLY_ADD',s.ma('SINE',s.ma('MULTIPLY',s.ma('ADD',rad,wob),2*math.pi/ridge)),.5,.5);return e,rid
    def done(s,**kw):
        b=s.N('ShaderNodeBsdfPrincipled');o=s.N('ShaderNodeOutputMaterial');s.L(b.outputs[0],o.inputs[0]);s.b=b
        for k,q in kw.items():
            k=k.replace('_',' ');q=(*q[:3],1) if isinstance(q,tuple) else q;s.put(b.inputs[k],q)
        return s.m

def _condense(name,tris,outline,top,n,root,seed,hole=None,rmin=.07,rmax=.75,bins=10):
    """render script"""
    r=rnd(seed);cell=1.3;H={};out=[];inn=[];x0,x1,y0,y1=outline
    def free(p,q):
        a,b,c=(int(math.floor(t/cell)) for t in p)
        for i in(-1,0,1):
            for j in(-1,0,1):
                for k in(-1,0,1):
                    for w,s in H.get((a+i,b+j,c+k),()):
                        if (w-p).length_squared<((s+q)*.93)**2:return False
        return True
    def add(p,nn,q,L,extra=0):
        if free(p,q):H.setdefault(tuple(int(math.floor(t/cell)) for t in p),[]).append((p,q));L.append((p,nn,q,extra));return True
    hr=lambda p:math.hypot((p.x-hole[0])/hole[2],(p.y-hole[1])/hole[3]) if hole else 9
    def cast():
        if r.random()<.80:h=tris.ray_cast(V((r.uniform(x0,x1),r.uniform(y0,y1),top+5)),V((0,0,-1)))
        else:
            a=r.uniform(0,2*math.pi);c=V(((x0+x1)/2+r.uniform(-.35,.35)*(x1-x0),(y0+y1)/2+r.uniform(-.42,.42)*(y1-y0),r.uniform(.5,top)));d=V((math.cos(a),math.sin(a),0));h=tris.ray_cast(c+d*160,-d)
        return h if h[0] is not None else None
    if hole:
        for i in range(150):
            a=i*2.39996;k=1.05+.05*r.random();q=r.uniform(.12,.30);h=tris.ray_cast(V((hole[0]+math.cos(a)*(hole[2]*k+q),hole[1]+math.sin(a)*(hole[3]*k+q),top+5)),V((0,0,-1)))
            if h[0] is not None:add(h[0],h[1],q,out)
    sizes=sorted((min(rmax,rmin*math.exp(abs(r.gauss(0,.86)))) for _ in range(n)),reverse=True)
    for q in sizes:
        for _ in range(7):
            h=cast()
            if not h:continue
            p,nn=h[0],h[1];d=hr(p)
            if d*min(hole[2],hole[3])-q<min(hole[2],hole[3]) if hole and d<1.6 else False:continue
            if add(p,nn,q,out):break
    if hole:
        for q in sorted((r.uniform(.09,.34) for _ in range(1500)),reverse=True):
            a=r.uniform(0,6.283);k=math.sqrt(r.random());h=tris.ray_cast(V((hole[0]+math.cos(a)*hole[2]*k,hole[1]+math.sin(a)*hole[3]*k,top+5)),V((0,0,-1)))
            if h[0] is not None:add(h[0],h[1],q*(1.15-.5*(1-k)),inn,max(0,min(bins-1,int((1-k*(1+r.uniform(-.09,.09)))*bins))))
    def build(nm,L):
        VV=[];FF=[];B0=0;GR=[]
        for big in(True,False):
            S_=[x for x in L if (x[2]>.26)==big]
            if not S_:continue
            sg,rg=(18,6) if big else (9,3);T=[];F=[]
            for i in range(rg):
                a=i/rg*math.pi/2;ra,hi=math.cos(a)**.8,math.sin(a)
                T+=[(ra*math.cos(2*math.pi*j/sg),ra*math.sin(2*math.pi*j/sg),hi) for j in range(sg)]
            T.append((0,0,1));T=np.array(T)
            for i in range(rg-1):F+=[(i*sg+j,i*sg+(j+1)%sg,(i+1)*sg+(j+1)%sg,(i+1)*sg+j) for j in range(sg)]
            C=[((rg-1)*sg+j,(rg-1)*sg+(j+1)%sg,rg*sg,rg*sg) for j in range(sg)];F=np.array(F+C)
            P=np.array([tuple(x[0]) for x in S_]);N=np.array([tuple(x[1]) for x in S_]);N/=np.linalg.norm(N,axis=1,keepdims=True);R=np.array([x[2] for x in S_]);rr=np.random.default_rng(seed+big);u=np.cross(N,np.where(np.abs(N[:,:1])>.8,[[0,1.,0]],[[1.,0,0]]));u/=np.linalg.norm(u,axis=1,keepdims=True);w=np.cross(N,u)
            ang=np.arctan2(T[:,1],T[:,0]);ph=rr.uniform(0,6.28,(len(S_),2));am=np.clip((R-.12)*.45,0,.16)[:,None];wob=1+am*np.sin(2*ang[None]+ph[:,:1])+am*.5*np.sin(3*ang[None]+ph[:,1:]);X=T[None,:,0]*wob*R[:,None];Y=T[None,:,1]*wob*R[:,None];Z=T[None,:,2]*(R*rr.uniform(.46,.64,len(S_)))[:,None]-.012
            Q=P[:,None]+u[:,None]*X[...,None]+w[:,None]*Y[...,None]+N[:,None]*Z[...,None];VV.append(Q.reshape(-1,3));FF.append((F[None]+np.arange(len(S_))[:,None,None]*len(T)+B0).reshape(-1,4));GR.append((np.repeat([x[3] for x in S_],len(T)),np.repeat(P,len(T),0)));B0+=len(S_)*len(T)
        if not VV:return None,None
        vv=np.concatenate(VV)*MM;ff=np.concatenate(FF);me=D.meshes.new(nm);me.from_pydata(vv.tolist(),[],[tuple(f) if f[2]!=f[3] else tuple(f[:3]) for f in ff.tolist()]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(D.materials.get('condense23') or mat_water('condense23'));o=link(D.objects.new(nm,me),root);return o,(vv,np.concatenate([g[0] for g in GR]),np.concatenate([g[1] for g in GR])*MM)
    o,_=build(name,out);keys=[];o2=None
    if inn:
        o2,(vv,gb,cen)=build(name+'_收口',inn);sk=o2.shape_key_add(name='b');sk.data.foreach_set('co',(cen-np.array([0,0,.05*MM])).astype(np.float32).ravel())
        for i in range(bins):
            k=o2.shape_key_add(name='k%d'%i);k.value=0;co=np.where((gb==i)[:,None],vv,cen-np.array([0,0,.05*MM]));k.data.foreach_set('co',co.astype(np.float32).ravel());keys.append(k)
    print('PROPS',name,len(out),'+',len(inn),'drops',sum(len(x.data.polygons) for x in(o,o2) if x),'faces');return o,o2,keys

_LCD='''c-qy}&uZH+90%~9r(k7}Ro>0rn!0%d)5FLiIEKB5d+B-fJYt7JcG)}hMRrgq<g`}^GwjgIV1^#1(O~T>DK3tE*cfAM3K;Z>^wUp&iGHDYvL|V~#&kvF19?J0SIW@a{#?e}Zk+K}cE|dyqI-q@bny?ytMa_?Dbj_l21G?*CG?hBL8c>!t%ROyb7CZzK$>1hBg6?NtvGySf=z53C+s~w$%Kr&)3w>1k6hQu1wQEIlKO(mReopxcJh`ox}r>w7Z#f{BQr{kM8$JR42X6Z{hZQQ^7weU3XLG~_*|!#+0&QaYPg?jj5eG2*$d{68cFE&>ck6uf3TOcm^S`VuFFPv8FM5DNt&%Kh`HpZ^bZzR66H0`C9#TjG$#^Ha3Yz4<fvKku)kbU-H5Kuscnlww2U~`7e6e85sq^%KJ;YP2$zZkwp=9iZTZzo=_E2@+lcZ(S~+cmms*LNf=(lPxc#)3oj?-Fqc90UhE{Ie=-EQtLqzfYZZD`HgIQbVqEOgDNOUMt=|-ZS*fttcKMIE^OlJ|fe2T=(R<TC-x?J$J@+!zIGAqhI>m9qVS|T8xE+Lhgx;B_QY01z^krRoD=LIYGg1dq@hKBT?6<+4766@B>IGCn>5Z<;WOmQ8v)_Xb_rMSdtPh?vLix4-lEBsJ;y=<J$Si_E(e1Zdclls%J9S8HeuEe$a>kIk=)QvgK'''
W_,H_=36.,64.;FACE=10.25;KEYTOP=.85;LX,LY,LW,LH=0,17.5,21.6,15.
KEYS={'call':(-10.3,1.6,7.6,4.2),'end':(10.3,1.6,7.6,4.2)}
for _i,_c in enumerate('123456789*0#'):KEYS[_c]=((_i%3-1)*9.8,-8.5-(_i//3)*6.1,8.8,5.0)
ABC={'2':'ABC','3':'DEF','4':'GHI','5':'JKL','6':'MNO','7':'PQRS','8':'TUV','9':'WXYZ','0':'OPER'}
def _dome(x,y,k):
    cx,cy,w,h=KEYS[k];return FACE+KEYTOP-.13*((x-cx)/(w/2))**2-.17*((y-cy)/(h/2))**2
def _plastic(name,base,rough,wear=(.42,.36,.27),smudges=(),hole=None,wet=False,grain=0,cloud=1.,chipk=.52,metal=1.,lit=None,dust=0.):
    n=_N(name);E=n.vattr('edge');nz=n.noise(420,4);big=n.noise(55,3)
    worn=n.rng(n.ma('ADD',E,n.ma('MULTIPLY',n.ma('SUBTRACT',big,.5),.9)),.62,.95);chip=n.rng(n.ma('ADD',n.ma('MULTIPLY',E,chipk),n.ma('ADD',n.ma('MULTIPLY',n.noise(170,5),.75),n.ma('MULTIPLY',big,.35))),1.02,1.05);sc=n.scratches(60,.3,.007)
    R=n.ma('MULTIPLY_ADD',big,.20*cloud,rough-.10*cloud);R=n.ma('ADD',R,n.ma('MULTIPLY',sc,.22));R=n.ma('SUBTRACT',R,n.ma('MULTIPLY',worn,rough*.55))
    for i,(cx,cy,rx,ry,a) in enumerate(smudges):
        e,rid=n.smudge(cx,cy,rx,ry,a);mk=n.ma('MULTIPLY',n.rng(e,1.05,.80),n.rng(n.noise(330,3),.34,.55));R=n.ma('ADD',R,n.ma('MULTIPLY',mk,n.ma('MULTIPLY_ADD',rid,.24,.05)))
    C=n.mix(n.ma('MULTIPLY',sc,.35),base,(.10,.10,.105));C=n.mix(chip,C,wear);h=n.ma('ADD',n.ma('MULTIPLY',nz,grain),n.ma('ADD',n.ma('MULTIPLY',chip,-1.),n.ma('MULTIPLY',sc,-.16)));nor=n.bump(h,.00009,.8)
    if wet:
        haze=n.rng(n.noise(700,4),.25,.7,.62,1.)
        if hole:
            e,rid=n.smudge(*hole,0.,.00046);e=n.ma('ADD',e,n.ma('MULTIPLY',n.ma('SUBTRACT',n.noise(900,2),.5),.16));d=n.ma('MAXIMUM',_attr(n.N,'dry'),.001);inside=n.rng(n.ma('DIVIDE',e,d),1.04,.95);haze=n.ma('MULTIPLY',haze,n.ma('SUBTRACT',1.,n.ma('MULTIPLY',inside,n.ma('MULTIPLY_ADD',rid,-.30,1.))))
        C=n.mix(n.ma('MULTIPLY',haze,.085),C,(.70,.76,.80));R=n.ma('ADD',R,n.ma('MULTIPLY',haze,.24))
    if dust:
        du=n.ma('MULTIPLY',n.rng(n.noise(2600,2),.66,.70),n.rng(n.noise(120,3),.42,.62));C=n.mix(n.ma('MULTIPLY',du,dust),C,(.42,.41,.38));R=n.ma('ADD',R,n.ma('MULTIPLY',du,.5))
    n.done(Base_Color=C,Roughness=n.ma('MINIMUM',R,.9),Normal=nor,Metallic=n.ma('MULTIPLY',chip,metal))
    if lit:n.b.inputs['Emission Color'].default_value=(*lit,1);n.L(n.ma('MULTIPLY',n.ma('MULTIPLY',_attr(n.N,'lcd'),1.1),n.rng(n.ma('ADD',big,n.ma('MULTIPLY',E,-.25)),.15,.7,.35,1.)),n.b.inputs['Emission Strength'])
    n.b.inputs['IOR'].default_value=1.52;return n.m
def _metal(name,col,rough,E=True,tarnish=.5):
    n=_N(name);big=n.noise(70,4);sc=n.scratches(70,.7,.010);C=n.mix(n.rng(big,.35,.7,0.,tarnish),col,tuple(c*.35 for c in col));R=n.ma('ADD',n.ma('MULTIPLY_ADD',big,.22,rough-.08),n.ma('MULTIPLY',sc,.15));return n.done(Base_Color=C,Roughness=R,Metallic=1.,Normal=n.bump(sc,.00002,.5))
def _flat(name,col,rough=.5,coat=0,spec=.5):
    m,t,N,L=_mat(name);b=N('ShaderNodeBsdfPrincipled');o=N('ShaderNodeOutputMaterial');L(b.outputs[0],o.inputs[0]);b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat;b.inputs['Specular IOR Level'].default_value=spec;return m
def _lcdimg():
    if 'lcd23' in D.images:return D.images['lcd23']
    ix=np.unpackbits(np.frombuffer(zlib.decompress(base64.b85decode(_LCD)),np.uint8)).reshape(100,144)[::-1].astype(np.float32);a=np.ones((100,144,4),np.float32);a[...,:3]=ix[...,None];im=D.images.new('lcd23',144,100);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(a.ravel());im.update();im.pack();return im
def _lcdmat(name,glow,smear,wet):
    """render script"""
    n=_N(name);uv=n.N('ShaderNodeTexCoord').outputs['UV'];q=n.N('ShaderNodeSeparateXYZ');n.L(uv,q.inputs[0]);u,v=q.outputs[0],q.outputs[1]
    def cells(dx,dy):
        m=n.N('ShaderNodeMapping');n.L(uv,m.inputs[0]);m.inputs[1].default_value=(dx/144,dy/100,0);t=n.N('ShaderNodeTexImage');t.image=_lcdimg();t.interpolation='Closest';t.extension='CLIP';n.L(m.outputs[0],t.inputs[0]);w=n.N('ShaderNodeSeparateXYZ');n.L(m.outputs[0],w.inputs[0])
        g=n.ma('MULTIPLY',n.ma('GREATER_THAN',n.ma('FRACT',n.ma('MULTIPLY',w.outputs[0],144.)),.10),n.ma('GREATER_THAN',n.ma('FRACT',n.ma('MULTIPLY',w.outputs[1],100.)),.10));return n.ma('MULTIPLY',n.ma('MULTIPLY_ADD',t.outputs[0],.95,.05),g)
    ink=n.ma('MAXIMUM',cells(0,0),n.ma('MULTIPLY',cells(-.45,.55),.30))
    lamp=lambda a,b,k:n.ma('EXPONENT',n.ma('MULTIPLY',n.ma('ADD',n.ma('POWER',n.ma('SUBTRACT',u,a),2),n.ma('POWER',n.ma('SUBTRACT',v,b),2)),-k))
    bl=n.ma('ADD',n.ma('ADD',n.ma('MULTIPLY',lamp(-.02,.42,9.),.62),n.ma('MULTIPLY',lamp(1.02,.55,11.),.42)),.52);bl=n.ma('MULTIPLY',bl,n.rng(n.noise(230,3),.25,.7,.84,1.))
    sc=n.scratches(70,.9,.007);R=n.ma('MULTIPLY_ADD',n.noise(80,3),.12,.03)
    for s in smear:e,rid=n.smudge(*s);R=n.ma('ADD',R,n.ma('MULTIPLY',n.rng(e,1.05,.75),n.ma('MULTIPLY_ADD',rid,.22,.08)))
    if wet:R=n.ma('ADD',R,.2)
    du=n.ma('MULTIPLY',n.rng(n.noise(2600,2),.64,.68),n.rng(n.noise(130,3),.40,.60));clear=n.ma('SUBTRACT',1.,n.ma('MULTIPLY',ink,.93))
    C=n.mix(ink,(.105,.165,.105),(.010,.016,.011));C=n.mix(n.ma('MULTIPLY',du,.6),C,(.40,.39,.36));C=n.mix(n.ma('MULTIPLY',sc,.3),C,(.3,.32,.3))
    return n.done(Base_Color=C,Roughness=n.ma('ADD',R,n.ma('MULTIPLY',sc,.2)),Emission_Color=(.20,.80,.30),Emission_Strength=n.ma('MULTIPLY',n.ma('MULTIPLY',_attr(n.N,'lcd'),glow),n.ma('MULTIPLY',bl,clear)))
def black_phone(at,rot=(0,0,0),screen='log',wet=False,print_key='call',drops=1.0,glow=1.6,seed=1,name='黑手机'):
    p=Prop();root=p.root=link(D.objects.new(name,None));root.location=at;root.rotation_euler=rot;root.empty_display_size=.02;kx,ky,kw,kh=KEYS[print_key];hole=(kx+.2,ky-.1,kw*.5,kh*.53)
    shell=_plastic(name+'_壳',(.010,.010,.011),.40,smudges=((-8,-22,7,5,.4),),wet=wet,grain=.10);front=_plastic(name+'_面',(.014,.014,.015),.27,smudges=((11,27,6,4.6,.7),(-15,5,5,7,-.3),(15,-16,5,7,.2)),hole=hole if wet else None,wet=wet,dust=.55)
    trim=_metal(name+'_边',(.62,.62,.61),.22,tarnish=.35);dark=_flat(name+'_缝',(.002,.002,.002),.8)

    b=_B();P=[(6,0,0,.05),(4,0,0,.1),(2.6,.3,0,.3),(1.4,.95,0,.6),(.6,1.9,0,.6),(.1,3.3,0,.45),(0,4.9,0,.35),(0,5.9,0,.55),(.22,6.0,3,0),(.22,6.2,3,0),(0,6.3,1,.6),(0,7.3,1,.45),(.10,8.3,1,.6),(.45,9.2,1,.85),(1.0,9.85,1,1.),(1.7,10.15,1,.85),(2.4,10.24,1,.4),(3.0,FACE,1,.05),(3.3,FACE,1,0)]
    b.loft([_rr(W_,H_,7,inset=i,z=z,n=22) for i,z,_,_ in P],cap0=True,edge=[e for *_,e in P],mats=[m for _,_,m,_ in P]);body=b.make(name+'_机身',[shell,front,trim,dark],root)
    g=_B();ww,wh=LW+4.4,LH+3.6;g.loft([_rr(ww,wh,1.8,LX,LY,FACE-.05,12),_rr(ww,wh,1.8,LX,LY,FACE+.14,12,.02),_rr(ww,wh,1.8,LX,LY,FACE+.26,12,.18),_rr(ww,wh,1.8,LX,LY,FACE+.30,12,.45),_rr(ww,wh,1.8,LX,LY,FACE+.30,12,.7)],edge=[0,.6,.9,.3,0]);sm=((3.5,20,6,4.6,.9),(-8,13,4.5,3.4,-.5));win=g.make(name+'_屏窗',[_plastic(name+'_窗',(.004,.004,.005),.10,smudges=sm,wet=wet,cloud=.6,chipk=.30,metal=0.,dust=.7)],root)
    me=D.meshes.new('d');z=(FACE+.33)*MM;me.from_pydata([((LX+a*LW/2)*MM,(LY+c*LH/2)*MM,z) for a,c in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(0,1,2,3)]);uv=me.uv_layers.new()
    for l,q in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):l.uv=q
    me.materials.append(_lcdmat(name+'_屏',glow,sm,wet));disp=p.disp=link(D.objects.new(name+'_屏幕',me),root)
    q=_B();ey=29.2;q.loft([_rr(9.5,1.5,.75,0,ey,FACE-.05,12),_rr(9.5,1.5,.75,0,ey,FACE+.12,12),_rr(9.5,1.5,.75,0,ey,FACE+.15,12,.15),_rr(9.5,1.5,.75,0,ey,FACE+.04,12,.30)],mats=[0,0,0,1])
    for i in range(9):q.loft([_circ(.27,(i-4)*.92,ey,FACE+.055,14)],1);q.loft([_circ(.31,(i-4)*.92,ey,FACE+.055,14),_circ(.25,(i-4)*.92,ey,FACE+.085,14)],0,cap1=False)
    q.loft([_circ(.32,0,-30.2,FACE+.02,16)],1)
    for y,l in((17,6.5),(9,6.5)):
        R=[]
        for ins,o in((0,-.6),(0,.4),(.2,.65),(.6,.72)):R.append([(-17.85-o,y+a,3.6+c) for a,c,_ in _rr(l,2.,1.,0,0,0,8,ins)])
        q.loft(R,2)
    ear=q.make(name+'_听筒',[trim,dark,shell],root)

    kb=_B()
    for k,(cx,cy,w,h) in KEYS.items():
        r=min(w,h)*.42;R=[];ed=[]
        for ins,z,e in((-.0,-.3,0),(0,KEYTOP-.62,.1),(.09,KEYTOP-.34,.5),(.27,KEYTOP-.15,.85),(.52,KEYTOP-.05,.7),(.85,KEYTOP,.25),(1.2,KEYTOP,.0),(1.55,KEYTOP,0)):
            L=_rr(w,h,r,cx,cy,0,9,ins);R.append([(x,y,(_dome(x,y,k)-KEYTOP+z) if z>KEYTOP-.4 else FACE+z) for x,y,_ in L]);ed.append(e)
        cz=[(cx+(x-cx)*.35,cy+(y-cy)*.35) for x,y,_ in R[-1]];R.append([(x,y,_dome(x,y,k)) for x,y in cz]);ed.append(0);kb.loft(R,{'call':3,'end':4}.get(k,0),edge=ed)
        kb.loft([_rr(w,h,r,cx,cy,FACE+.012,9,-.30),_rr(w,h,r,cx,cy,FACE+.014,9,0)],1,cap1=False)

    for w,h,z0,m in((10.4,5.4,0,2),(9.8,4.8,.25,0)):kb.loft([_rr(w,h,2.2,0,1.5,FACE+z,12,i) for i,z in((0,-.3),(0,.3+z0),(.12,.5+z0),(.4,.62+z0),(.9,.66+z0),(1.5,.60+z0))],m,edge=[0,.2,.7,.8,.3,0])
    keym=_plastic(name+'_键',(.013,.013,.0145),.30,wear=(.10,.10,.10),smudges=((0,-20.7,4,2.6,.2),(9.8,-8.5,4,2.7,-.3)) if not wet else (),hole=hole if wet else None,wet=wet,grain=.04,chipk=.40,metal=0.);cap=lambda n_,c,l:_plastic(name+n_,c,.30,wear=tuple(min(1,q*2+.05) for q in c),hole=hole if wet else None,wet=wet,grain=.03,chipk=.40,metal=0.,lit=l);keys=p.keys=kb.make(name+'_键盘',[keym,dark,trim,cap('_绿键',(.016,.17,.05),(.05,1,.22)),cap('_红键',(.26,.018,.016),None)],root);disp['lcd']=keys['lcd']=1.0 if screen=='log' else 0.0
    it=[];iN=_N(name+'_字');ib=iN.done(Base_Color=(.60,.61,.58),Roughness=.5);tr=iN.N('ShaderNodeBsdfTransparent');mx=iN.N('ShaderNodeMixShader');u_=None
    for k_,amt in(('5',.34),('2',.20),('0',.26),('1',.16),('3',.12),('8',.14),('call',.24)):
        e,_=iN.smudge(*KEYS[k_][:2],4.2,2.9,0);w_=iN.ma('MULTIPLY',iN.rng(e,1.15,.2),amt);u_=w_ if u_ is None else iN.ma('MAXIMUM',u_,w_)
    keep=iN.ma('GREATER_THAN',iN.ma('MULTIPLY_ADD',iN.noise(1500,4),.6,iN.ma('MULTIPLY',iN.noise(330,3),.4)),iN.ma('ADD',u_,.36));iN.L(keep,mx.inputs[0]);iN.L(tr.outputs[0],mx.inputs[1]);iN.L(iN.b.outputs[0],mx.inputs[2]);iN.L(mx.outputs[0],next(q for q in iN.t.nodes if q.type=='OUTPUT_MATERIAL').inputs[0]);ink=gr=rd=ib
    for k in '123456789*0#':
        cx,cy,*_=KEYS[k];s=ABC.get(k);it.append((k,cx-(1.9 if s else 0),cy-(.4 if k=='*' else 0),3.5))
        if s:it.append((s,cx+1.6,cy-.25,1.35))
    near=lambda x,y:min(KEYS,key=lambda k:max(abs(x-KEYS[k][0])/KEYS[k][2],abs(y-KEYS[k][1])/KEYS[k][3]));zf=lambda x,y:_dome(x,y,near(x,y));lab=_text(it,ink,root,name+'_印字',zf);D_=[]
    for k,m,a0 in(('call',gr,0),('end',rd,math.pi/2+math.pi/4)):
        cx,cy,*_=KEYS[k];vs=[];n=26;A=-.75 if k=='call' else 0
        for i in range(n+1):
            t=-1+2*i/n;x=t*1.45;y=.40*(1-t*t);w=.22+.40*max(0,(abs(t)-.62)/.38)**.6
            for s_ in(1,-1):
                X=x;Y=y+(w if s_>0 else -w)*(.55 if s_>0 else 1)
                X,Y=X*math.cos(A)-Y*math.sin(A),X*math.sin(A)+Y*math.cos(A);vs.append(((cx+X)*MM,(cy+Y)*MM,(_dome(cx+X,cy+Y,k)+.03)*MM))
        me=D.meshes.new('ic');me.from_pydata(vs,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n)]);me.materials.append(m);D_.append(link(D.objects.new(name+'_图标_'+k,me),root))
        me.update()
        if me.polygons[0].normal.z<0:me.flip_normals()
    p.parts=[body,win,disp,ear,keys,lab,*D_];p.bins=[];p.film=[keys];keys['dry']=1.0
    if wet:
        vs=[];fs=[]
        for o in(body,win,keys):b0=len(vs);vs+=[v.co/MM for v in o.data.vertices];fs+=[tuple(b0+i for i in f.vertices) for f in o.data.polygons]
        o,o2,p.bins=_condense(name+'_水珠',BVHTree.FromPolygons(vs,fs),(-18,18,-32,32),FACE,int(7000*drops),root,seed,hole);p.parts+=[o,o2]
    bpy.context.view_layer.update();p.key=p.pt(hole[0],hole[1],FACE+1);p.screen=p.pt(LX,LY,FACE+.4);return p

CW,CL,CT=78.,94.,14.5
def _silver(name,inside=False,wet=False):
    n=_N(name);x,y,z=n.xyz();E=n.vattr('edge');big=n.noise(38,4);fine=n.noise(240,4);sc=n.scratches(34,.2,.010);sc2=n.scratches(80,.8,.012);sc=n.ma('MAXIMUM',sc,n.ma('MULTIPLY',sc2,.6))
    if inside:
        C=n.mix(n.rng(big,.40,.66),(.86,.60,.26),(.70,.56,.36));return n.done(Base_Color=C,Metallic=1.,Roughness=n.ma('MULTIPLY_ADD',big,.25,.16),Normal=n.bump(sc,.00002,.6))
    ax=n.ma('MULTIPLY',x,1000.);ay=n.ma('MULTIPLY',y,1000.)
    ph=n.ma('MULTIPLY',n.ma('SINE',n.ma('MULTIPLY',ay,2*math.pi/5.2)),.62);w=n.ma('ADD',ax,ph);cut=n.ma('ABSOLUTE',n.ma('SINE',n.ma('MULTIPLY',w,math.pi/1.05)));cut=n.ma('POWER',cut,.7);barley=n.ma('MULTIPLY',n.ma('SINE',n.ma('MULTIPLY',ay,2*math.pi/2.6)),.12);H=n.ma('ADD',cut,barley)
    ex=n.ma('SQRT',n.ma('ADD',n.ma('POWER',n.ma('DIVIDE',ax,13.),2),n.ma('POWER',n.ma('DIVIDE',ay,17.),2)));plate=n.rng(ex,1.0,1.03);ring=n.rng(n.ma('ABSOLUTE',n.ma('SUBTRACT',ex,1.06)),.025,.0)
    bx=n.ma('MAXIMUM',n.ma('SUBTRACT',n.ma('ABSOLUTE',ax),CW/2-5.6),n.ma('SUBTRACT',n.ma('ABSOLUTE',ay),CL/2-5.6));field=n.ma('MULTIPLY',n.rng(bx,.05,-.05),plate);bd=n.rng(n.ma('ABSOLUTE',n.ma('SUBTRACT',bx,.75)),.28,.05)
    rub=n.rng(n.ma('ADD',big,n.ma('MULTIPLY',E,.35)),.50,.78);deep=n.ma('MULTIPLY',field,n.ma('MULTIPLY_ADD',rub,-.72,1.));h=n.ma('ADD',n.ma('MULTIPLY',H,deep),n.ma('ADD',n.ma('MULTIPLY',ring,-.8),n.ma('MULTIPLY',bd,-.8)));low=n.ma('MULTIPLY',deep,n.rng(H,.62,.10));low=n.ma('MAXIMUM',low,n.ma('MULTIPLY',n.ma('MAXIMUM',ring,bd),.9))
    dirt=n.ma('MULTIPLY',low,n.rng(fine,.25,.6,.55,1.));tar=n.ma('MULTIPLY',n.rng(n.ma('SUBTRACT',big,n.ma('MULTIPLY',E,.25)),.40,.62),.45);C=n.mix(tar,(.90,.88,.84),(.52,.44,.33));C=n.mix(n.ma('MULTIPLY',dirt,.86),C,(.035,.028,.022));R=n.ma('ADD',n.ma('MULTIPLY_ADD',fine,.14,.11),n.ma('ADD',n.ma('MULTIPLY',tar,.25),n.ma('ADD',n.ma('MULTIPLY',dirt,.3),n.ma('MULTIPLY',sc,.12))))
    if wet:R=n.ma('ADD',R,.16)
    dent=n.noise(26,1);nor=n.bump(dent,.0016,.35);nor=n.bump(h,.00016,.9,nor);nor=n.bump(n.ma('MULTIPLY',sc,-1.),.00003,.8,nor);return n.done(Base_Color=C,Metallic=n.ma('MULTIPLY_ADD',dirt,-.6,1.),Roughness=R,Normal=nor)
def cigarette_case(at,rot=(0,0,0),open=14,wet=False,drops=1.0,seed=3,name='银烟盒'):
    p=Prop();root=p.root=link(D.objects.new(name,None));root.location=at;root.rotation_euler=rot;root.empty_display_size=.02;hg=p.hinge=link(D.objects.new(name+'_合页',None),root);hz=CT/2;hx=-CW/2-.9;hg.location=(hx*MM,0,hz*MM);hg.rotation_euler=(0,-math.radians(open),0);hg.empty_display_size=.01;out=_silver(name+'_银',wet=wet);gilt=_silver(name+'_镀金',True);dark=_flat(name+'_暗',(.004,.003,.003),.8)
    PR=[(8,0,0),(5,.02,0),(3.2,.28,.2),(1.7,.95,.5),(.7,2.0,.8),(.15,3.4,.7),(0,4.8,.5),(0,6.75,.7),(.12,7.02,.9),(.55,7.05,.6),(.95,7.0,.2),(1.0,6.6,0),(1.05,3.6,0),(1.8,2.0,0),(3.4,1.2,0),(6,1.0,0),(9,1.0,0)]
    def half(nm,up):
        b=_B();R=[]
        for i,z,_ in PR:
            L=_rr(CW,CL,9,inset=i,z=z,n=16)
            R.append(L if not up else [(x,-y,CT-c) for x,y,c in L])
        b.loft(R,cap0=True,edge=[e for *_,e in PR],mats=[0]*10+[1]*7);return b
    lo=half('d',False).make(name+'_底',[out,gilt],root);lid=half('u',True).make(name+'_盖',[out,gilt],hg);lid.location=(-hx*MM,0,-hz*MM)

    k=_B();cy=lambda r,y0,y1,n=24:[[(hx+q*math.cos(2*math.pi*i/n),y,hz+q*math.sin(2*math.pi*i/n)) for i in range(n)][::-1] for y,q in((y0,r*.7),(y0+.25,r),(y1-.25,r),(y1,r*.7))]
    for i in range(7):y=-33+i*9.5;k.loft(cy(1.55,y+.12,y+9.38),0,cap0=True,edge=[.6,.9,.9,.6])
    k.loft(cy(.7,-34,34.5),0,cap0=True);kn=k.make(name+'_轴',[_metal(name+'_轴银',(.80,.77,.72),.2)],root)
    c=_B();c.loft([[(CW/2+o,a,4.4+d) for a,d,_ in _rr(13,3.6,1.7,0,0,0,10,i)] for i,o in((0,-.4),(0,.7),(.25,1.15),(.7,1.35),(1.2,1.35))],0,edge=[0,.4,.9,.9,.3])
    ct=c.make(name+'_扣',[_metal(name+'_扣银',(.84,.81,.76),.14)],root)

    pn=_N(name+'_烟纸');x,y,z=pn.xyz();pp=pn.done(Base_Color=pn.mix(pn.rng(pn.noise(120,3),.4,.75),(.80,.77,.70),(.66,.58,.46)),Roughness=.8,Normal=pn.bump(pn.ma('SINE',pn.ma('MULTIPLY',y,2*math.pi/.0011)),.000012,.6));cn=_N(name+'_滤嘴');cork=cn.done(Base_Color=cn.mix(cn.rng(cn.noise(900,3),.52,.62),(.60,.30,.095),(.78,.50,.22)),Roughness=.6);tn=_N(name+'_烟丝');tob=tn.done(Base_Color=tn.mix(tn.rng(tn.noise(1500,3),.35,.65),(.05,.018,.006),(.34,.16,.05)),Roughness=.9,Normal=tn.bump(tn.noise(1600,3),.0004,1.));wh=_flat(name+'_滤棉',(.72,.66,.55),.9);cigs=[]
    for i,(cx,yo,a) in enumerate(((CW/2-6.0,.8,.006),(CW/2-14.4,-1.6,-.012))):
        c=_B();r=3.9;ci=lambda y,q:[(q*math.cos(2*math.pi*j/40)*(1+.012*math.sin(j*.9+y)),y,q*math.sin(2*math.pi*j/40)*(1-.02*math.sin(y*.13+i))) for j in range(40)][::-1]
        c.loft([ci(-41.6,.05),ci(-41.6,2.2),ci(-41.6,3.62),ci(-41.75,3.8),ci(-41.75,r),ci(-28,r),ci(-20.2,r),ci(-20.15,r+.05),ci(-20.1,r)]+[ci(-20+j*4.0,r) for j in range(1,15)]+[ci(41.6,r),ci(41.7,3.78),ci(41.3,3.7),ci(41.0,2.),ci(41.2,.05)],mats=[3,3,3,0,1,1,1,0]+[0]*16+[2]*4,cap1=True);o=c.make(name+'_烟%d'%i,[pp,cork,tob,wh],root);o.location=(cx*MM,yo*MM,(1.0+r+.05)*MM);o.rotation_euler=(0,i*1.3,a);cigs.append(o)
    b=_B();r=rnd(seed)
    for _ in range(46):
        x,y=r.uniform(8,CW/2-3),r.uniform(-40,40);a=r.uniform(0,3.14);l,w=r.uniform(.5,1.8),r.uniform(.12,.25);d=V((math.cos(a),math.sin(a),0));s_=V((-d.y,d.x,0));z=1.08+r.random()*.15;q=[V((x,y,z))+d*l*u+s_*w*v for u,v in((-1,-1),(1,-1),(1,1),(-1,1))];b.loft([[tuple(t) for t in q],[(t.x,t.y,t.z+.2) for t in q]],0)
    cr=b.make(name+'_碎烟',[tob],root,False);el=_B();yb=6.;el.loft([[(-32,yb-2.2,1.2),(-32,yb+2.2,1.2),(-32,yb+2.2,1.6),(-32,yb-2.2,1.6)],[(6,yb-2.2,1.5),(6,yb+2.2,1.5),(6,yb+2.2,1.9),(6,yb-2.2,1.9)],[(CW/2-19,yb-2.2,8.0),(CW/2-19,yb+2.2,8.0),(CW/2-19,yb+2.2,8.4),(CW/2-19,yb-2.2,8.4)],[(CW/2-14.4,yb-2.2,9.1),(CW/2-14.4,yb+2.2,9.1),(CW/2-14.4,yb+2.2,9.5),(CW/2-14.4,yb-2.2,9.5)],[(CW/2-6,yb-2.2,9.1),(CW/2-6,yb+2.2,9.1),(CW/2-6,yb+2.2,9.5),(CW/2-6,yb-2.2,9.5)],[(CW/2-1.8,yb-2.2,6.),(CW/2-1.8,yb+2.2,6.),(CW/2-1.8,yb+2.2,6.4),(CW/2-1.8,yb-2.2,6.4)]],0,cap0=True);en=_N(name+'_松紧');band=el.make(name+'_松紧带',[en.done(Base_Color=(.05,.035,.025),Roughness=.9,Normal=en.bump(en.ma('SINE',en.ma('MULTIPLY',en.xyz()[1],2*math.pi/.0006)),.00008,1.))],root)
    p.parts=[lo,lid,kn,ct,*cigs,cr,band];p.bins=[];p.film=[]
    if wet:
        vs=[(v.co/MM) for v in lid.data.vertices];o,_,_=_condense(name+'_水珠',BVHTree.FromPolygons(vs,[tuple(f.vertices) for f in lid.data.polygons]),(-CW/2,CW/2,-CL/2,CL/2),CT,int(14000*drops),hg,seed);o.location=lid.location;p.parts.append(o)
    bpy.context.view_layer.update();p.mouth=p.pt(CW/2,0,hz+math.sin(math.radians(open))*CW*.5);return p
