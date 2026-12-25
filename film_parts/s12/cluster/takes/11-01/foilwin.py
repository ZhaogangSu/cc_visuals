"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector,noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import st139 as S
def tris(cy,cz,half,sp,amp,seed):
    """render script"""
    r=np.random.RandomState(seed);hy,hz=half;ny,nz=max(2,int(2*hy/sp)+3),max(2,int(2*hz/sp)+3)
    Y,Z=np.meshgrid(np.arange(ny)-(ny-1)/2,np.arange(nz)-(nz-1)/2,indexing='ij');P=np.stack([Y,Z],-1).reshape(-1,2)*sp+(r.rand(ny*nz,2)-.5)*sp*.95
    h=(r.rand(len(P))**.8*np.sign(r.rand(len(P))-.5))*sp*amp
    v,_,f,ov,_,_=delaunay_2d_cdt([Vector(p) for p in P],[],[],0,1e-7)
    src=[o[0] if o else 0 for o in ov];b=BVHTree.FromPolygons([(a.x,a.y,float(h[k])) for a,k in zip(v,src)],f)
    def H(y,z):
        q=b.ray_cast(Vector((y-cy,z-cz,9)),Vector((0,0,-1)))[0];return q.z if q else 0.
    return H
def helpers(m):
    nt=m.node_tree;n=nt.nodes;L=nt.links
    def nd(t,**k):
        x=n.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def ma(op,*a,clamp=False):
        x=nd('Math',operation=op);x.use_clamp=clamp
        for i,v in enumerate(a):
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    def tex(kind,scale,vec=None,stretch=None,**k):
        x=nd('Tex'+kind,**({'feature':k.pop('feature')} if 'feature' in k else {}))
        x.inputs['Scale'].default_value=scale
        for a,b in k.items():x.inputs[a].default_value=b
        if vec is None:vec=nd('NewGeometry').outputs['Position']
        if stretch:mp=nd('Mapping');mp.inputs['Scale'].default_value=stretch;L.new(vec,mp.inputs[0]);vec=mp.outputs[0]
        L.new(vec,x.inputs['Vector']);return x.outputs[0]
    def rng(x,a,b,c=0.,d=1.):
        m=nd('MapRange');m.interpolation_type='SMOOTHSTEP';L.new(x,m.inputs[0])
        for i,v in enumerate((a,b,c,d)):m.inputs[i+1].default_value=v
        return m.outputs[0]
    def mix(f,a,b):
        m=nd('Mix');m.data_type='RGBA';L.new(f,m.inputs[0])
        for i,v in((6,a),(7,b)):
            if isinstance(v,tuple):m.inputs[i].default_value=(*v,1)
            else:L.new(v,m.inputs[i])
        return m.outputs[2]
    return nt,n,L,nd,ma,tex,rng,mix
def foil_mat():
    m=S.mat('tinfoil',(.80,.81,.82),.2,1.);nt,n,L,nd,ma,tex,rng,mix=helpers(m);b=n['Principled BSDF']
    big=tex('Noise',7,Detail=6.,Distortion=1.2);fine=tex('Noise',420,Detail=4.);roll=tex('Noise',90,stretch=(1,26,1),Detail=3.);cr=tex('Voronoi',310,feature='DISTANCE_TO_EDGE')
    grime=rng(big,.56,.74);L.new(mix(ma('MULTIPLY',grime,.55),(.80,.81,.82),(.22,.17,.11)),b.inputs['Base Color'])
    L.new(ma('ADD',ma('ADD',.19,ma('MULTIPLY',roll,.12)),ma('MULTIPLY',grime,.30)),b.inputs['Roughness'])
    bp=nd('Bump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0004
    L.new(ma('ADD',ma('MULTIPLY',fine,.5),ma('ADD',ma('MULTIPLY',roll,.25),ma('MINIMUM',ma('MULTIPLY',cr,3),.5))),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);return m
def build(HX,HY,HZ,y0,y1,z0,z1,na=640,seed=4):
    rg=random.Random(seed);half=(max(HY-y0,y1-HY)+.1,max(HZ-z0,z1-HZ)+.1);RF=.0175;LF=.0120
    lay=[(tris(HY,HZ,half,.30,.045,seed+9),9),(tris(HY,HZ,half,.12,.085,seed),9),(tris(HY,HZ,half,.043,.040,seed+1),9),(tris(HY,HZ,half,.0145,.050,seed+2),9),(tris(HY,HZ,(.24,.24),.0052,.075,seed+3),.20),(tris(HY,HZ,(.075,.075),.0019,.09,seed+4),.055)]
    Rm=math.hypot(*half);nr=int(math.log(Rm/RF)/(2*math.pi/na*1.35));inner=46
    rho=[RF-LF+LF*(j/inner) for j in range(inner)]+[RF*(Rm/RF)**(j/nr) for j in range(nr+1)]

    cut=[];a=rg.uniform(0,.6)
    while a<2*math.pi-.35:cut.append(a);a+=rg.choice([.35,.5,.8,1.2,1.6])*rg.uniform(.85,1.2)
    P=[(rg.uniform(1.1,3.9),rg.uniform(.38,1.)) for _ in cut]
    def petal(t):
        i=max([k for k,c in enumerate(cut) if c<=t],default=len(cut)-1);n=len(cut);c0=cut[i];c1=cut[(i+1)%n];w=(c1-c0)%(2*math.pi);d0=(t-c0)%(2*math.pi);return i,min(d0,w-d0),d0/w
    V=[];pet=[petal(2*math.pi*i/na) for i in range(na)];tipn=[];depth=[]
    for i in range(na):
        t=2*math.pi*i/na;k,edge,u=pet[i];c,s=math.cos(t),math.sin(t)
        tip=LF*P[k][1]*(1-.55*abs(2*u-1)**1.6)*(1+.30*noise.noise((c*11,s*11,seed))+.22*noise.noise((c*37,s*37,seed+2))+.16*noise.noise((c*120,s*120,seed+5)));tipn.append(tip)
    for j,p in enumerate(rho):
        for i in range(na):
            t=2*math.pi*i/na;k,edge,u=pet[i];c,s=math.cos(t),math.sin(t);x=0;r=p
            if p<RF:
                q=RF-p;ph=P[k][0]*(1+.25*noise.noise((c*9,s*9,7)));m=8;r=RF
                for e in range(m):be=ph*min(1,((e+.5)/m*q/LF)*1.25);r-=math.cos(be)*q/m;x+=math.sin(be)*q/m
            ov=1+(.17*math.sin(2*t+.8)+.10*math.sin(3*t+2.1)+.16*noise.noise((c*2.2,s*2.2,31)))*math.exp(-max(0,p-RF)/.02);y,z=HY+c*r*ov,HZ+s*r*ov;h=0
            for H,lim in lay:
                w=1. if lim>1 else max(0,min(1,(lim-r)/lim*2.2))
                if w>0:h+=H(y,z)*w
            h*=min(1,.6+max(0,r-RF)*16)
            wr=abs(((t*13/(2*math.pi)+1.6*noise.noise((c*2.3,s*2.3,2))+.5*noise.noise((c*7,s*7,4)))%1)*2-1);h+=(wr-.5)*.0007*max(0,.45+1.3*noise.noise((c*2.1+4,s*2.1,6+r*40)))*math.exp(-max(0,r-RF)/.016)*min(1,.3+r/RF*.5)
            V.append((HX+h+x,y,z))
    F=[];NR=len(rho)
    for j in range(NR-1):
        pm=rho[j];q=RF-pm
        for i in range(na):
            i2=(i+1)%na
            if q>0:
                if q>tipn[i] or pet[i][0]!=pet[i2][0]:continue
                if pet[i][1]*RF<q*.10+.00006:continue
            a=V[j*na+i]
            if not(y0-.004<a[1]<y1+.004 and z0-.004<a[2]<z1+.004):continue
            F.append((j*na+i,j*na+i2,(j+1)*na+i2,(j+1)*na+i))
    used=np.unique(np.array(F).ravel());mp=np.full(len(V),-1);mp[used]=np.arange(len(used));V=[V[k] for k in used];F=[tuple(int(mp[k]) for k in f) for f in F]
    o=S.mesh('tinfoil_2C',V,F,foil_mat(),True);sm=o.modifiers.new('thick','SOLIDIFY');sm.thickness=.00006;sm.offset=-1

    tp=S.mat('old_tape',(.27,.27,.255),.48);nt,n,L,nd,ma,tex,rng,mix=helpers(tp);b=n['Principled BSDF'];g=tex('Noise',14,Detail=6.);w1=tex('Wave',420);L.new(mix(rng(g,.45,.7),(.30,.30,.285),(.13,.11,.085)),b.inputs['Base Color'])
    bp=nd('Bump');bp.inputs['Strength'].default_value=.3;bp.inputs['Distance'].default_value=.0005;L.new(ma('ADD',w1,g),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    bv=BVHTree.FromPolygons(V,F);cy=(y0+y1)/2
    def tape(y,z,l,a,w=.048):
        nx,nw=int(l/.004),13;vs=[];ca,sa=math.cos(a),math.sin(a);sd=rg.random()*99
        for i in range(nx+1):
            for j in range(nw):
                u=(i/nx-.5)*l;v=(j/(nw-1)-.5)*w;e=min(i,nx-i)
                if e==0:u+=.004*noise.noise((v*300,sd,0))
                yy,zz=y+ca*u-sa*v,z+sa*u+ca*v;q=bv.ray_cast(Vector((HX+.3,yy,zz)),Vector((-1,0,0)))[0];x=max(q.x if q else HX,HX-.004)+.0007+.0012*abs(noise.noise((u*60,v*60,sd)))
                if e<9 and sd>50:x+=.006*(1-e/9)**2*(j/nw)
                vs.append((x,yy,zz))
        S.mesh('tape',vs,[(i*nw+j,i*nw+j+1,(i+1)*nw+j+1,(i+1)*nw+j) for i in range(nx) for j in range(nw-1)],tp,True)
    tape(HY+.075,HZ-.115,.27,-.32);tape(3.70,4.98,.20,1.52);tape(3.695,5.62,.24,1.6);tape(4.51,5.06,.17,1.7);tape(4.50,5.75,.2,1.5);tape(4.05,4.60,.3,.05);tape(4.2,6.03,.32,-.04);tape(3.86,4.86,.16,.9)
    return o
def sash(win):
    """render script"""
    m=S.mat('peeling_sash',(.5,.47,.4),.6);nt,n,L,nd,ma,tex,rng,mix=helpers(m);b=n['Principled BSDF'];pos=nd('NewGeometry').outputs['Position']
    big=tex('Noise',11,pos,Detail=8.,Roughness=.66,Distortion=.7);ck=tex('Voronoi',105,pos,(1,1,.4),feature='DISTANCE_TO_EDGE');ck2=tex('Voronoi',280,pos,feature='DISTANCE_TO_EDGE');gr=tex('Noise',60,pos,(1,1,.06),Detail=6.);gr2=tex('Noise',22,pos,Detail=7.)
    bare=rng(ma('ADD',big,ma('MULTIPLY',ma('SUBTRACT',.09,ma('MINIMUM',ck,.09)),1.6)),.585,.60);crack=ma('MAXIMUM',ma('MULTIPLY',rng(ck,.03,.004),rng(gr2,.36,.56)),ma('MULTIPLY',rng(ck2,.04,.0),rng(gr2,.45,.6)))
    paint=mix(rng(gr2,.38,.72),(.47,.44,.36),(.27,.235,.175));wood=mix(gr,(.10,.075,.055),(.24,.20,.16));c=mix(ma('MULTIPLY',crack,.85),paint,(.045,.035,.025));L.new(mix(bare,c,wood),b.inputs['Base Color']);L.new(ma('ADD',.5,ma('MULTIPLY',bare,.35)),b.inputs['Roughness'])
    h=ma('SUBTRACT',ma('SUBTRACT',1,ma('MULTIPLY',crack,.6)),ma('MULTIPLY',bare,ma('SUBTRACT',1.1,ma('MULTIPLY',gr,.5))));bp=nd('Bump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.0016;L.new(h,bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    for i,mm in enumerate(win.data.materials):
        if mm.name.startswith('窗框'):win.data.materials[i]=m
    bv=win.modifiers.new('bevel','BEVEL');bv.width=.003;bv.segments=2;bv.limit_method='ANGLE'

    rg=random.Random(21);V=[];F=[];M=win.matrix_world;W=M.inverted();B_=BVHTree.FromPolygons([M@v.co for v in win.data.vertices],[tuple(p.vertices) for p in win.data.polygons]);cp=S.mat('paint_chip',(.44,.41,.33),.55)
    for i in range(420):
        y=rg.uniform(3.62,4.58);z=rg.uniform(4.5,5.9)
        if i%2:z=rg.uniform(5.285,5.335)
        q=B_.ray_cast(Vector((-8.3,y,z)),Vector((-1,0,0)))
        if not q[0] or abs(q[1].x)<.9:continue
        p=q[0]
        if p.x<-8.685:continue
        s=rg.uniform(.002,.0075);el=rg.uniform(.4,1.);a=rg.uniform(0,6.28);cu=rg.uniform(.2,1.1);b0=len(V);nn=6
        for j in range(nn):
            for k in range(nn):
                u,v=j/(nn-1)-.5,k/(nn-1)-.5;w=s*(1+.35*noise.noise((u*3+i,v*3,0)));uu,vv=u*w*2,v*w*2*el;V.append((p.x+.0004+cu*s*(u+.5)**2,p.y+uu*math.cos(a)-vv*math.sin(a),p.z+uu*math.sin(a)+vv*math.cos(a)))
        F+=[(b0+j*nn+k,b0+j*nn+k+1,b0+(j+1)*nn+k+1,b0+(j+1)*nn+k) for j in range(nn-1) for k in range(nn-1)]
    o=S.mesh('paint_chips',V,F,cp,True);t=o.modifiers.new('t','SOLIDIFY');t.thickness=.0004
def dirt_mat(HY,HZ):
    """render script"""
    m=bpy.data.materials.new('pane_dirt');m.use_nodes=True;nt,n,L,nd,ma,tex,rng,mix=helpers(m);n.clear();pos=nd('NewGeometry').outputs['Position'];s=nd('SeparateXYZ');L.new(pos,s.inputs[0]);a=ma('SUBTRACT',s.outputs[1],HY);b=ma('SUBTRACT',s.outputs[2],HZ);r=ma('SQRT',ma('ADD',ma('MULTIPLY',a,a),ma('MULTIPLY',b,b)))
    runs=tex('Noise',46,pos,(1,1,.05),Detail=5.,Roughness=.7);spots=tex('Voronoi',150,pos);cl=tex('Noise',5,pos,Detail=6.,Distortion=1.);cry=tex('Voronoi',85,pos,feature='DISTANCE_TO_EDGE');fern=tex('Noise',26,pos,Detail=12.,Roughness=.78,Distortion=2.6)
    down=ma('MULTIPLY',ma('MAXIMUM',ma('DIVIDE',b,-.75),0),1.);side=ma('DIVIDE',ma('ABSOLUTE',ma('SUBTRACT',s.outputs[1],4.1)),.43)
    fm=rng(ma('ADD',ma('ADD',ma('MULTIPLY',ma('POWER',down,1.8),.75),ma('MULTIPLY',ma('POWER',side,6),.6)),ma('SUBTRACT',cl,.5)),.38,.80);frost=ma('MULTIPLY',fm,ma('ADD',rng(fern,.38,.66,.15,.95),rng(cry,.05,.0,0,.25)),clamp=True)
    dirt=ma('ADD',ma('MULTIPLY',rng(runs,.50,.72),.16),ma('MULTIPLY',rng(spots,.16,.08),ma('MULTIPLY',rng(cl,.5,.65),.22)));dirt=ma('ADD',dirt,ma('MULTIPLY',rng(cl,.35,.75),.07))
    near=rng(r,.05,.13);al=ma('MULTIPLY',ma('MAXIMUM',frost,dirt),near,clamp=True)
    df=nd('BsdfDiffuse');L.new(mix(rng(frost,.05,.25),(.30,.25,.18),(.78,.83,.88)),df.inputs[0]);tl=nd('BsdfTranslucent');L.new(df.inputs[0].links[0].from_socket,tl.inputs[0]);a1=nd('MixShader');a1.inputs[0].default_value=.4;L.new(df.outputs[0],a1.inputs[1]);L.new(tl.outputs[0],a1.inputs[2])
    tr=nd('BsdfTransparent');mx=nd('MixShader');L.new(al,mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(a1.outputs[0],mx.inputs[2]);o=nd('OutputMaterial');L.new(mx.outputs[0],o.inputs[0]);return m
