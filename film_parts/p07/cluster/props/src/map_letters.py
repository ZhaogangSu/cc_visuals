"""render script"""
import bpy,os,sys,math,random,numpy as np
from mathutils import Vector as V,noise as N
HERE=os.path.dirname(os.path.abspath(__file__));TX='/tmp/claude-0/s/901010009134/scratchpad/n22/ph/map_letters/';D=bpy.data
for o in list(D.objects): D.objects.remove(o)
sys.path.insert(0,os.path.join(HERE,'../../takes/22-02'));sys.path.insert(0,HERE);import layout22 as Y;import map_letters_sheets as LS;from layout22 import *
C=D.collections.new('map_letters');bpy.context.scene.collection.children.link(C);exec(open(HERE+'/_kit22.py').read());O=V((0,-.45,.022));TH=.00015
root=emp('map_letters');MAP=emp('MAP',par=root);G=np.load(TX+'geo.npz');rr=random.Random(77)

FOLD=(1,6,11);SWEAT=(2,7,10,14);own0=Y.own
def own(h,p,m):
    z=own0(h,p,m)
    if z is None: return None
    k=h['k'];x,y=loc(h,p)
    if k in FOLD: z+=.0032*math.exp(-abs(y)/.020)*(1+.25*N.noise(V((x*20,k,0))))
    a=.00045
    if k in SWEAT: d=math.hypot((x-.038)/.055,(y+.0635)/.075);a+=.0017*max(0,1-d)**.5 if d<1 else 0
    q=V((p.x*34,p.y*34,k*3.1));z+=a*(1-min(1,abs(N.noise(q))*3.2)+.5*(N.noise(q*2.3)+1)*.6)
    return z+.00022*(N.noise(V((p.x*130,p.y*130,k)))+1)
Y.own=own;zk=LS.zk

IM={}
def img(n):
    if n not in IM: i=D.images.load(TX+n+'.jpg');i.name='map_'+n;i.colorspace_settings.name='Non-Color';i.pack();IM[n]=i
    return IM[n]
def paper(name,tex=None,hero=False):
    m=M(name,(.80,.745,.62),.72);k=NT(m);mm=k.n('ShaderNodeUVMap',uv_map='mm').outputs[0]
    def tx(im,v,ip='Cubic'): q=k.n('ShaderNodeTexImage',interpolation=ip);q.image=img(im);k.set(q,0,v);s=k.n('ShaderNodeSeparateColor');k.set(s,0,q.outputs[0]);return s.outputs
    a=tx('paper',k.scale(mm,(1/.0155,1/.0091,1)));b=tx('paper',k.scale(mm,(1/.0215,1/.0126,1),(0,0,1.1)));big=tx('paper',k.scale(mm,(1/.31,1/.31,1),(0,0,.4)),'Linear')
    tooth=k.m('ADD',k.m('MULTIPLY',a[0],.55),k.m('MULTIPLY',b[0],.45));fine=k.noise(mm,9000,2);T=k.map(k.m('ADD',k.m('MULTIPLY',tooth,.75),k.m('MULTIPLY',fine,.25)),.34,.66,sm=False)
    fl=k.map(k.noise(k.scale(mm,(1,.16,1),(0,0,.7)),2600,2,dist=2.5),.70,.78);fl2=k.map(k.noise(k.scale(mm,(.16,1,1),(0,0,.3)),2300,2,dist=2.5),.71,.79)
    col=k.mix(k.m('MULTIPLY',fl,.10),(.815,.762,.640),(.52,.44,.33));col=k.mix(k.m('MULTIPLY',fl2,.30),col,(.90,.87,.79));col=k.mix(k.map(k.noise(mm,22,3),.35,.75,0,.22),col,(.74,.675,.545));col=k.mix(k.m('MULTIPLY',k.m('SUBTRACT',1,T),.10),col,(.55,.49,.38))
    if tex:
        t=tx(tex,k.n('ShaderNodeUVMap',uv_map='UV').outputs[0]);g=t[0]
        if not hero:
            st=k.map(t[2],.485,.15,0,1,False);col=k.mix(st,col,(.30,.155,.062));col=k.mix(k.map(t[2],.505,.56,0,.35,False),col,(.90,.86,.76))
        cov=k.map(k.m('SUBTRACT',k.m('MULTIPLY',g,1.55),k.m('MULTIPLY',k.m('SUBTRACT',1,T),.70)),.10,.62,0,1);smd=k.m('MULTIPLY',g,.42);f=k.m('MAXIMUM',k.m('MULTIPLY',cov,k.map(g,.15,.9,.80,.965,False)),smd)
        col=k.mix(f,col,(.030,.030,.033));k.put('Roughness',k.m('SUBTRACT',.74,k.m('MULTIPLY',cov,k.map(g,.3,.97,.04,.12,False))));k.put('Metallic',k.m('MULTIPLY',cov,.06));k.put('Specular IOR Level',k.m('SUBTRACT',.35,k.m('MULTIPLY',cov,.24)))
        k.bump(t[1],.0003 if hero else .00016,1.)
        if hero: k.put('Alpha',k.map(t[2],.40,.60,sm=False))
        th=k.m('SUBTRACT',1,k.m('MULTIPLY',cov,.45))
    k.put('Base Color',col);k.bump(big[1],.0008,.45);k.bump(tooth,.0000085,.8);k.bump(fine,.000004,.5)
    if not tex: k.put('Specular IOR Level',.35)
    return m
PM=[paper('map_paper_%d'%i,'atlas%d'%i) for i in range(3)];PB=paper('map_paper_back');HM=paper('hero_paper','hero',True)
HB=paper('hero_paper_back')

def uvs(me,name,arr):
    u=me.uv_layers.new(name=name);li=np.zeros(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);u.data.foreach_set('uv',arr[li].astype(np.float32).ravel())
nu,nv=34,50;NF=0
for h in SH[:-1]:
    k=h['k'];vs=[];uv=[];mm=[];fs=[];n1=nu+1;rnd=.0016
    for lay_ in(0,1):
        for j in range(nv+1):
            for i in range(nu+1):
                x,y=lerp(-HW,HW,i/nu),lerp(-HL,HL,j/nv)
                if i in(0,nu) and j in(0,nv): x*=.9975;y*=.9982
                p=h['c']+V((x*h['ca']-y*h['sa'],x*h['sa']+y*h['ca']));p2=h['c']+(p-h['c'])*.9995
                z=zk(h,p2,None);vs.append((p.x-O.x,p.y-O.y,z-O.z+(TH if lay_==0 else 0)));q=k%6;u,v=(x+HW)/(2*HW),(y+HL)/(2*HL);u=min(max(u,.0006),.9994);v=min(max(v,.0004),.9996)
                a,b=(q%3),(q//3);uv.append(((a*1365+u*1365)/4096,(b*2048+v*2048)/4096));mm.append((x+k*.0137+.5,y+k*.0091+.5))
    B=n1*(nv+1);mi=[]
    for j in range(nv):
        for i in range(nu): a=j*n1+i;fs+=[(a,a+1,a+n1+1,a+n1),(B+a,B+a+n1,B+a+n1+1,B+a+1)];mi+=[0,1]
    ring=[i for i in range(n1)]+[j*n1+nu for j in range(1,nv+1)]+[nv*n1+i for i in range(nu-1,-1,-1)]+[j*n1 for j in range(nv-1,0,-1)]
    for a,b in zip(ring,ring[1:]+ring[:1]): fs.append((a,B+a,B+b,b));mi.append(1)
    o=mesh('MAP_SHEET_%02d'%k,vs,fs,[PM[k//6],PB],par=MAP);uvs(o.data,'UV',np.array(uv));uvs(o.data,'mm',np.array(mm));o.data.polygons.foreach_set('material_index',mi)
    sh=np.zeros(len(fs),bool)+True;sh[2*nu*nv:]=False;o.data.polygons.foreach_set('use_smooth',sh);NF+=len(fs)

Hs=G['Hs'];AL=G['AL'].astype(np.float32);MK=G['mk'];RPS=G['rp'];n0=Hs.shape[0]
def samp(A,u,v):
    x=min(max(u/.184*n0-.5,0),n0-1.001);y=min(max(v/.267*n0-.5,0),n0-1.001);i,j=int(x),int(y);x-=i;y-=j;return float((A[j,i]*(1-x)+A[j,i+1]*x)*(1-y)+(A[j+1,i]*(1-x)+A[j+1,i+1]*x)*y)
def hz0(u,v): p=hero_w(min(max(u,.0001),.1839),min(max(v,.0001),.2669));e=max(abs(u/.092-1),abs(v/.1335-1));return own(SH[-1],V((p.x,p.y)),1)+.0030-.0017*max(0,(e-.55)/.45)**2
def hh(u,v): return hz0(u,v)+samp(Hs,u,v)
def hp(u,v,z=0): p=hero_w(u,v);return V((p.x-O.x,p.y-O.y,hh(u,v)-O.z+z))
def grid(L,n,peaks):
    t=np.linspace(0,L,4000);d=np.ones(4000)
    for c,w,a in peaks: d+=a*np.exp(-((t-c)/w)**4)
    c=np.r_[0,np.cumsum((d[1:]+d[:-1])/2)];return np.interp(np.linspace(0,c[-1],n+1),c,t)
nu,nv=340,400;U=grid(.184,nu,[(m[0],.010,(1.2,2.2,3.4)[i]) for i,m in enumerate(MK)]);W=grid(.267,nv,[(.15,.08,.7)])
Z=np.array([[hz0(u,v) for u in U[::4]] for v in W[::4]]);import itertools
vs=[];uv=[];mm=[];al=np.zeros((nv+1,nu+1))
for j,v in enumerate(W):
    j0=min(j//4,Z.shape[0]-2);fy=(v-W[j0*4])/(W[j0*4+4]-W[j0*4])
    for i,u in enumerate(U):
        i0=min(i//4,Z.shape[1]-2);fx=(u-U[i0*4])/(U[i0*4+4]-U[i0*4]);z=(Z[j0,i0]*(1-fx)+Z[j0,i0+1]*fx)*(1-fy)+(Z[j0+1,i0]*(1-fx)+Z[j0+1,i0+1]*fx)*fy;p=hero_w(u,v);vs.append((p.x-O.x,p.y-O.y,z+samp(Hs,u,v)-O.z));uv.append((u/.184,v/.267));mm.append((u+.5,v+.5));al[j,i]=samp(AL,u,v)
n1=nu+1;fs=[(j*n1+i,j*n1+i+1,(j+1)*n1+i+1,(j+1)*n1+i) for j in range(nv) for i in range(nu) if al[j:j+2,i:i+2].max()>.01]
ring=[i for i in range(n1)]+[j*n1+nu for j in range(1,nv+1)]+[nv*n1+i for i in range(nu-1,-1,-1)]+[j*n1 for j in range(nv-1,0,-1)];nt_=len(fs);B=len(vs)
for a in ring: vs.append((vs[a][0],vs[a][1],vs[a][2]-TH));uv.append((.01,.01));mm.append(mm[a])
for q in range(len(ring)): e=(q+1)%len(ring);fs.append((ring[q],B+q,B+e,ring[e]))
hero=mesh('MAP_HERO',vs,fs,[HM,HB],par=MAP);uvs(hero.data,'UV',np.array(uv));uvs(hero.data,'mm',np.array(mm));hero.data.polygons.foreach_set('material_index',[0]*nt_+[1]*(len(fs)-nt_));NF+=len(fs)

fw=M('paper_fibre',(.88,.84,.74),.9);fg=M('paper_fibre_grey',(.24,.235,.23),.75);lead=M('lead',(.030,.031,.035),.46,.25)
E_=G['edge'];TV=[];TF=[];TM=[];TU=[]
def lip(E,sd,i):
    """render script"""
    v_=[float(e[1]) for e in E];u_=[float(e[0]) for e in E];s_=[float(e[4]) for e in E]
    if len(v_)<4: return
    n=max(8,int((v_[-1]-v_[0])/.00007));m=7;b=len(TV);k_=9.1*i+sd
    for a in range(n+1):
        v=v_[0]+(v_[-1]-v_[0])*a/n;u=float(np.interp(v,v_,u_));st=float(np.interp(v,v_,s_));j1,j2,j3=N.noise(V((v*330,k_,0))),N.noise(V((v*1500,k_,3))),N.noise(V((v*6200,k_,7)))
        w=max(.00008,(.00055+.0011*max(0,j1)+.00045*j2+.00022*j3))*min(1,st*1.6);dv=.00025*j2;base=hh(u-(-sd)*.0003,v)-O.z
        for c in range(m+1):
            t=c/m;x=(-sd)*(t*w-.00035);z=((.0010*t*t+.0004*N.noise(V((v*420,k_,t*1.5)))*t) if sd<0 else -.0007*t*t+.00015*N.noise(V((v*500,k_,t*2)))*t)*min(1,st*1.6);p=hero_w(u+x,v+dv*t);TV.append(V((p.x-O.x,p.y-O.y,base+.00004+z)));TU.append((u+x+.5,v+dv*t+.5))
    for a in range(n):
        for c in range(m): e=b+a*(m+1)+c;TF.append((e,e+1,e+m+2,e+m+1) if sd<0 else (e,e+m+1,e+m+2,e+1));TM.append(1 if c>=1 else 0)
RUN=[];
for e in E_:
    if not RUN or e[1]<RUN[-1][-1][1]-1e-9 or e[3]!=RUN[-1][-1][3]: RUN.append([])
    RUN[-1].append(e)
for q in RUN:
    for sd in(-1,1): e=[x for x in q if x[2]==sd];lip(e,sd,int(q[0][3]))
grey=M('hero_paper_scuffed',(.16,.155,.15),.7,0);o=mesh('MAP_TORN',TV,TF,[grey,HB],par=MAP);uvs(o.data,'mm',np.array(TU));o.data.polygons.foreach_set('material_index',TM);o.data.polygons.foreach_set('use_smooth',[True]*len(TF));NF+=len(TF)
def tube(vs,fs,pts,rad,sides=3):
    b=len(vs);n=len(pts)
    for i,p in enumerate(pts):
        d=(pts[min(i+1,n-1)]-pts[max(i-1,0)]).normalized();a=d.cross(V((.31,.94,.12))).normalized();c=d.cross(a);q_=rad*(1 if i<n-1 else .3)
        for k in range(sides): q=2*PI*k/sides;vs.append(p+(a*math.cos(q)+c*math.sin(q))*q_)
    for i in range(n-1):
        for k in range(sides): j=(k+1)%sides;fs.append((b+i*sides+k,b+i*sides+j,b+(i+1)*sides+j,b+(i+1)*sides+k))
def hair(vs,fs,p,d,l,rad):
    d=d.normalized()*l;c=V((rr.gauss(0,1),rr.gauss(0,1),rr.gauss(-.2,.7)))*l*.28;tube(vs,fs,[p,p+d*.33+c*.5,p+d*.7+c,p+d+c*rr.uniform(-.2,1.6)],rad)
ca,sa=SH[-1]['ca'],SH[-1]['sa'];out=lambda sd:V((sd*ca,sd*sa,0))
a_=[];b_=[];c_=[];d_=[]
for u,v,sd,i,st in E_:
    for _ in range(rr.choice((0,1,1,2,4))):
        x=-sd*rr.uniform(-.0004,.0008);hair(a_,b_,hp(float(u)+x,float(v)+rr.uniform(-.0003,.0003),rr.uniform(-.0001,.0003 if sd<0 else 0)),V((rr.gauss(0,1),rr.gauss(0,1),rr.gauss(0,.35))),min(.0009,.00016*math.exp(rr.gauss(0,.7))),rr.uniform(.000004,.000009))
FZ=G['fz'];w=np.array([.12,.35,1.0])[FZ[:,2].astype(int)];ix=np.random.default_rng(3).choice(len(FZ),2300,p=w/w.sum())
for q in ix:
    u,v=float(FZ[q,0])+rr.gauss(0,.0008),float(FZ[q,1])+rr.gauss(0,.0008)
    if samp(AL,u,v)<.6: continue
    g=rr.random()<.65;hair(c_ if g else a_,d_ if g else b_,hp(u,v,-.00003),V((rr.gauss(0,1),rr.gauss(0,1),rr.uniform(0,.45))),rr.uniform(.00010,.00045),rr.uniform(.000004,.000009))
mesh('MAP_FIBRE',a_,b_,fw,par=MAP);mesh('MAP_FIBRE_GREY',c_,d_,fg,par=MAP);NF+=len(b_)+len(d_)

def zt(x,y):
    p=V((x,y));h=top(p)
    if h is None: return .0005
    if h is SH[-1]: u,v=loc(h,p);return hh(u+HW,v+HL)-O.z
    z=zk(h,p,None);return (z if z is not None else .026)+TH-O.z
def blob(vs,fs,c,s,fl=1):
    k=len(vs);vs+=[c+V((rr.uniform(.5,1.3)*x,rr.uniform(.5,1.3)*y,rr.uniform(.5,1.2)*z*fl))*s for x,y,z in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];fs+=[(k+a,k+b,k+c) for a,b,c in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
vs=[];fs=[]
for q in range(1500):
    i=rr.choices((0,1,2),(1,2.5,6))[0];m=MK[i];u=m[0]+rr.gauss(0,.0065);v=m[1]+rr.uniform(-.004,m[2]+.03)
    if not(.002<u<.182 and .002<v<.265) or samp(AL,u,v)<.95: continue
    s_=.00004*math.exp(rr.gauss(.35,.75));blob(vs,fs,hp(u,v,s_*.5),min(s_,.0005))
mesh('MAP_GRIT',vs,fs,lead,False,MAP);NF+=len(fs)
rub=M('rubber_crumb',(.50,.36,.32),.9);vs=[];fs=[]
for x,y,rx,ry,th in G['er']:
    for _ in range(46):
        a,b=rr.gauss(0,.42)*rx,rr.gauss(0,.9)*ry;px,py=x+a*math.cos(th)-b*math.sin(th),y+a*math.sin(th)+b*math.cos(th);l=rr.uniform(.0005,.0032);r0=rr.uniform(.00010,.00024);t=rr.uniform(0,7);bend=rr.uniform(-2.2,2.2);pts=[];X,Y_=px,py
        for i in range(6): pts.append((X,Y_));X+=math.cos(t)*l/5;Y_+=math.sin(t)*l/5;t+=bend/5
        b0=len(vs);z=zt(px,py);tube(vs,fs,[V((p[0]-O.x,p[1]-O.y,z+r0*.9+.0001*(i in(0,5)))) for i,p in enumerate(pts)],r0,6)
        for q in range(b0,len(vs)): vs[q]=vs[q]+V((N.noise(vs[q]*4000),N.noise(vs[q]*4000+V((9,0,0))),0))*r0*.4
mesh('MAP_RUBBINGS',vs,fs,rub,par=MAP);NF+=len(fs)

def lathe(name,pr,m,seg=28,jag=0,par=None):
    vs=[];fs=[]
    for k,(r_,z) in enumerate(pr):
        for i in range(seg): t=2*PI*i/seg;vs.append(V((r_*math.cos(t),r_*math.sin(t),z+(jag*N.noise(V((math.cos(t)*2+k,math.sin(t)*2,r_*900))) if k>=len(pr)-3 else 0))))
    for a in range(len(pr)-1):
        for i in range(seg): j=(i+1)%seg;fs.append((a*seg+i,a*seg+j,(a+1)*seg+j,(a+1)*seg+i))
    global NF;NF+=len(fs);return mesh(name,vs,fs,m,par=par or MAP)
m3=MK[2]
for u,v,l,a in((m3[0]-.0105,m3[1]+.112,.0058,.5),(m3[0]-.0072,m3[1]+.152,.0031,-.7),(m3[0]+.0085,m3[1]+.176,.0021,2.0)):
    o=lathe('MAP_LEAD',[(.00002,0),(.00030,.0002),(.00078,l*.35),(.00100,l*.6),(.00102,l*.92),(.0008,l),(.00045,l+.0002),(.00002,l+.0001)],lead,28,.0006);o.location=hp(u,v,.00100);o.rotation_euler=(0,PI/2,a)

wood=M('cedar',(.50,.29,.15),.72);k=NT(wood);c=k.crd('Object');g_=k.noise(k.scale(c,(1,1,.05)),2600,4,dist=.6);k.put('Base Color',k.mix(k.map(g_,.35,.7),(.60,.37,.20),(.36,.19,.09)));k.bump(g_,.00006,.8)
pt=M('pencil_green',(.012,.052,.034),.24,0,Coat_Weight=.5,Coat_Roughness=.12);k=NT(pt);bare=k.attr('bare');c=k.crd('Object');n_=k.noise(c,1500,4);e=k.map(k.m('ADD',bare,k.m('MULTIPLY',k.m('SUBTRACT',n_,.5),.8)),.46,.52)
scr=k.map(k.noise(k.scale(c,(1,1,.12)),900,3,dist=1),.66,.70);k.put('Base Color',k.mix(e,k.mix(k.m('MULTIPLY',scr,.25),(.012,.052,.034),(.10,.17,.13)),(.52,.31,.17)));k.put('Roughness',k.m('ADD',k.m('ADD',.22,k.m('MULTIPLY',e,.5)),k.m('MULTIPLY',k.noise(c,300,3),.16)));k.put('Coat Weight',k.m('SUBTRACT',.5,k.m('MULTIPLY',e,.5)));k.bump(k.m('SUBTRACT',1,e),.00009,.9)
gold=M('pencil_ferrule',(.62,.47,.20),.34,1);k=NT(gold);k.put('Roughness',k.map(k.noise(k.crd('Object'),700,4),.3,.7,.22,.55));er=M('rubber_end',(.46,.20,.17),.88);k=NT(er);n_=k.noise(k.crd('Object'),900,4);k.put('Base Color',k.mix(k.map(n_,.4,.65),(.50,.24,.20),(.16,.13,.13)));k.bump(n_,.0004,.8)
PL=.058;ns,nz_=72,150;PEN=emp('MAP_PENCIL',par=MAP);vs=[];fs=[];ba=[];bites=[(.0045,.3,.00085),(.0075,.55,.0007),(.0062,3.5,.0009),(.0095,3.2,.0006),(.0125,.1,.0006),(.0145,3.6,.00065),(.0038,2.0,.0005),(.0115,5.0,.0005)]
for j in range(nz_+1):
    z=PL*j/nz_
    for i in range(ns):
        t=2*PI*i/ns;q=(t%(PI/3))-PI/6;r_=min(.0033/math.cos(q),.00365);bz=0;dz=0
        for z0,t0,dp in bites:
            dt=(t-t0+PI)%(2*PI)-PI;w_=math.exp(-((z-z0)/.0008)**2-(dt*.0035/.0019)**2);r_-=dp*w_;r_+=dp*.22*math.exp(-((abs(z-z0)-.0014)/.0005)**2-(dt*.0035/.002)**2);bz=max(bz,w_*1.0)
        bz=max(bz,.55*math.exp(-((z)/.0012)**2),.62*math.exp(-((z-PL)/.0007)**2),.30*(z<.016),.42*(abs(q)>.47)*(N.noise(V((t*3,z*300,1)))>.15));r_+=.00005*N.noise(V((t*2,z*260,4)));ba.append(bz);vs.append(V((r_*math.cos(t),r_*math.sin(t),z)))
for j in range(nz_):
    for i in range(ns): a=j*ns;b=(i+1)%ns;fs.append((a+i,a+b,a+ns+b,a+ns+i))
o=mesh('PENCIL_BODY',vs,fs,pt,par=PEN);vcol(o,'bare',ba);NF+=len(fs)

vs=[];fs=[]
for j in range(15):
    f=j/14
    for i in range(ns): t=2*PI*i/ns;q=(t%(PI/3))-PI/6;r0=min(.0033/math.cos(q),.00365);r_=lerp(r0-.00006,.00112,f);vs.append(V((r_*math.cos(t),r_*math.sin(t),lerp(PL-.0004+(.0012 if abs(q)<.2 else 0),PL+.0118,f)+.00012*N.noise(V((t*3,f*9,2))))))
for j in range(14):
    for i in range(ns): a=j*ns;b=(i+1)%ns;fs.append((a+i,a+b,a+ns+b,a+ns+i))
mesh('PENCIL_CONE',vs,fs,wood,par=PEN);NF+=len(fs)
lathe('PENCIL_TIP',[(.00108,PL+.0112),(.00102,PL+.0126),(.00090,PL+.0131),(.0005,PL+.0129),(.00002,PL+.0130)],lead,32,.0008,PEN)
f_=[(.0031,.0005),(.0037,.0002)]
for q in range(5): f_+=[(.0037,-.0008-q*.0021),(.0034,-.0012-q*.0021),(.0034,-.0016-q*.0021),(.0037,-.0020-q*.0021)]
f_+=[(.00372,-.0118),(.0035,-.0121),(.0033,-.0120)];fe=lathe('PENCIL_FERRULE',f_[::-1],gold,56,0,PEN)
for v in fe.data.vertices:
    a=math.atan2(v.co.y,v.co.x);dn=math.exp(-((v.co.z+.0045)/.0016)**2)*(math.exp(-((a-.5)/.42)**2)+math.exp(-((a+2.6)/.42)**2));v.co.x*=1-.17*dn;v.co.y*=1-.17*dn
lathe('PENCIL_RUBBER',[(.00002,-.0146),(.0014,-.0146),(.0025,-.0142),(.0031,-.0132),(.0032,-.0115)],er,40,0,PEN)
u0,v0,u1,v1=.1735,.060,.1625,.129;zz=max(hh(lerp(u0,u1,f),lerp(v0,v1,f)) for f in np.linspace(-.15,1.1,30))-O.z;p=hero_w(u0,v0);p1=hero_w(u1,v1);PEN.rotation_mode='QUATERNION';PEN.location=(p.x-O.x,p.y-O.y,zz+.0038);PEN.rotation_quaternion=V((p1.x-p.x,p1.y-p.y,-.0006)).to_track_quat('Z','Y')

def shaving(u,v,turns,r0,seed):
    q_=random.Random(seed);n=int(turns*30);vs=[];fs=[];m_=[]
    for i in range(n+1):
        t=2*PI*i/30;w=.0040*(1+.22*N.noise(V((i*.5,seed,0))))*min(1,(i+2)/6,(n-i+2)/6);kk=1+.10*i/30
        for q in range(5): x=q/4;rad=(r0*.35+w*x)*kk;vs.append(V((rad*math.cos(t),rad*math.sin(t),.0014*i/30+.0026*(1-x)+.0005*math.sin(t*8)*x)))
    for i in range(n):
        for q in range(4): a=i*5+q;fs.append((a,a+1,a+6,a+5));m_.append(int(q==3))
    o=mesh('MAP_SHAVING',vs,fs,[wood,pt],par=MAP);vcol(o,'bare',[0]*len(vs));o.data.polygons.foreach_set('material_index',m_);a=o.modifiers.new('s','SOLIDIFY');a.thickness=.00012;p=hero_w(u,v);o.location=(p.x-O.x,p.y-O.y,zt(p.x,p.y)+.0005);o.rotation_euler=(q_.uniform(-.3,.3),q_.uniform(-.3,.3),q_.uniform(0,6))
    global NF;NF+=len(fs)*2
for q in((.119,.120,1.4,.004,1),(.166,.150,.8,.0045,2),(.120,.215,1.0,.004,3),(.069,.222,1.6,.0035,4),(.020,.090,.8,.0045,5),(.168,.240,1.2,.004,6)): shaving(*q)

def e3(n,p): return emp(n,p,par=MAP)
for i,m in enumerate(MK): e3('MAP_BANG_%d'%(i+1),hp(m[0],m[1]+.024+m[2]*(.5,.5,.72)[i]))
END=ys(-.725);rt=[at(END*i/160,0) for i in range(161)];pz=[]
for p in rt: pz.append(zt(p.x,p.y))
pz=np.convolve(np.pad(pz,6,'edge'),np.ones(13)/13,'valid')
cu=D.curves.new('MAP_ROUTE','CURVE');cu.dimensions='3D';sp=cu.splines.new('NURBS');sp.points.add(160);sp.use_endpoint_u=True;sp.order_u=4
for q,p,z in zip(sp.points,rt,pz): q.co=(p.x-O.x,p.y-O.y,z,1)
cu.use_path=True;link(D.objects.new('MAP_ROUTE',cu),MAP);e3('MAP_START',(rt[0].x-O.x,rt[0].y-O.y,pz[0]));e3('MAP_JUNCTION',(.35-O.x,0-O.y,zt(.35,0)));e3('MAP_END',(rt[-1].x-O.x,rt[-1].y-O.y,pz[-1]));e3('MAP_TEAR',hp(m3[0],m3[1]+.024+m3[2]*.72))
up();P=[o.matrix_world@V(q) for o in C.objects if o.type=='MESH' for q in o.bound_box];print('## 尺寸',[round(max(p[i] for p in P)-min(p[i] for p in P),4) for i in range(3)],'最低',round(min(p.z for p in P),4),'面',NF,sum(len(o.data.polygons) for o in C.objects if o.type=='MESH'))
for o in D.objects:
    if o.name.startswith('MAP_BANG') or o.name in('MAP_TEAR','MAP_START','MAP_JUNCTION','MAP_END'): print('##',o.name,[round(x,4) for x in o.matrix_world.translation+O])
bpy.ops.outliner.orphans_purge(do_recursive=True);out_=os.path.join(HERE,'../map_letters.blend');bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_),compress=True);print('## 文件 MB',round(os.path.getsize(out_)/1e6,2))
