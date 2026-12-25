"""render script"""
import bpy,math,random,numpy as np,s22 as K,text3d as T
from mathutils import Vector as V,Matrix,Euler,noise as N
from layout22 import *
D=bpy.data;S=bpy.context.scene;FR=S.frame_end
def link(o): S.collection.objects.link(o);return o

def air(o,co,fn,seed=0):
    """render script"""
    o.shape_key_add(name='Basis')
    for g in range(3):
        k=o.shape_key_add(name='air%d'%g,from_mix=False);z=fn(g)
        for i,q in enumerate(z): k.data[i].co.z=q
        k.slider_max=2
        for f in range(1,FR+1,2):
            t=f/30;near=1.0*math.exp(-((f-FCG[g])/16)**2)
            k.value=clamp(.22+.16*K.noise(40+g,t*.5)+near*.25*K.noise(50+g,t*2),0,2);k.keyframe_insert('value',frame=f)
FCG=(150,185,250)
nu,nv=20,30;vs=[];fs=[];uv=[];hs=[]
for h in SH[:-1]:
    b=len(vs)
    for j in range(nv+1):
        for i in range(nu+1):
            x,y=lerp(-HW,HW,i/nu),lerp(-HL,HL,j/nv);p=h['c']+V((x*h['ca']-y*h['sa'],x*h['sa']+y*h['ca']))
            p2=h['c']+V((x*h['ca']-y*h['sa'],x*h['sa']+y*h['ca']))*.9999;vs.append((p.x,p.y,zk(h,p2,None)));hs.append((h,p2))
    for j in range(nv):
        for i in range(nu): a=b+j*(nu+1)+i;fs.append((a,a+1,a+nu+2,a+nu+1));uv+=[(i/nu,j/nv),((i+1)/nu,j/nv),((i+1)/nu,(j+1)/nv),(i/nu,(j+1)/nv)]
me=D.meshes.new('MAP_PAPER');me.from_pydata(vs,[],fs);u=me.uv_layers.new();[setattr(u.data[i],'uv',q) for i,q in enumerate(uv)];me.shade_smooth()
pm=D.materials['pr_paper_map4'].copy();pm.name='map_paper';I=next(n for n in pm.node_tree.nodes if n.type=='TEX_IMAGE');I.image=D.images['paper_blank.jpg']
b=pm.node_tree.nodes['Bump'];b.inputs['Strength'].default_value=min(1,b.inputs['Strength'].default_value*1.6)
me.materials.append(pm);paper=link(D.objects.new('MAP_PAPER',me));air(paper,vs,lambda g:[zk(h,p,g) for h,p in hs])

def pencil(name):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;n=nt.nodes;L=nt.links;p=n['Principled BSDF']
    def M(op,a,b=None):
        q=n.new('ShaderNodeMath');q.operation=op
        for i,x in enumerate((a,b)):
            if x is None: continue
            if isinstance(x,(int,float)): q.inputs[i].default_value=x
            else: L.new(x,q.inputs[i])
        return q.outputs[0]
    geo=n.new('ShaderNodeNewGeometry');out=[]
    for sc in(2600,700):
        t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=sc;t.inputs['Detail'].default_value=2;L.new(geo.outputs['Position'],t.inputs['Vector']);out.append(t.outputs[0])
    e=n.new('ShaderNodeAttribute');e.attribute_name='edge';w=M('ADD',M('MULTIPLY',M('SUBTRACT',out[0],.5),2.2),M('MULTIPLY',M('SUBTRACT',out[1],.5),1.0))
    d=M('ADD',M('MULTIPLY',M('ABSOLUTE',e.outputs['Fac']),.85),w);al=M('MULTIPLY',M('MINIMUM',1,M('MAXIMUM',0,M('MULTIPLY',M('SUBTRACT',.86,d),2.4))),.88);L.new(al,p.inputs['Alpha'])
    p.inputs['Base Color'].default_value=(.040,.041,.047,1);p.inputs['Roughness'].default_value=.42;p.inputs['Metallic'].default_value=.25;return m
def tdraw(s): return 0
IV=[];IF=[];IT=[];IE=[];IH=[]
def stroke(pts,w,t0,t1=None,wob=.0009,seed=None,press=.35,gap=None):
    """render script"""
    seed=R.random()*99 if seed is None else seed;out=[];acc=0
    for a,b_ in zip(pts,pts[1:]):
        a,b_=V(a),V(b_);l=(b_-a).length;n=max(1,int(l/.0035))
        for i in range(n): out.append((a.lerp(b_,i/n),acc+l*i/n))
        acc+=l
    out.append((V(pts[-1]),acc));tot=max(acc,1e-6);run=[]
    def flush():
        if len(run)>1:
            b=len(IV)
            for i,(p,h,t,ww) in enumerate(run):
                d=(run[min(i+1,len(run)-1)][0]-run[max(i-1,0)][0]);d=d.normalized() if d.length>1e-9 else V((1,0));q=V((-d.y,d.x))*ww
                for e in(-1,0,1):
                    pp=p+q*e;z=zk(h,pp,None);z=z if z is not None else zk(h,p,None);IV.append((pp.x,pp.y,z+.00035+.00002*(len(IF)%7)));IT.append(t);IE.append(float(e)*1.0);IH.append((h,pp,p))
            for i in range(len(run)-1):
                for e in(0,1): a=b+i*3+e;IF.append((a,a+1,a+4,a+3))
        run.clear()
    last=None
    for p,s in out:
        t=TANG=None;p=p+V((nz(p.x*38,p.y*38,seed),nz(p.x*38,p.y*38,seed+31)))*wob*1.6
        h=top(p);h=None if h is HERO else h
        if h is not last: flush();last=h
        if h is None or (gap and gap(p)): flush();continue
        x=s/tot;ww=w*(1+press*nz(s*30,seed,3)*1.4)*(.55+.45*min(1,min(x,1-x)*tot/.004)+(.35 if x*tot<.003 else 0));run.append((p,h,t0(p) if callable(t0) else lerp(t0,t1 if t1 is not None else t0+6,x),ww))
    flush()
_ns={}
def near_s(p):
    k=(round(p.x*250),round(p.y*250))
    if k not in _ns: _ns[k]=min(((q.x-p.x)**2+(q.y-p.y)**2,c) for q,c in PC)[1]
    return _ns[k]
PC=list(zip(PTS[::4],CUM[::4]))
LAB=[]
def write(txt,s,o,size,al,t0,dur,tilt=0):
    """render script"""
    c=D.curves.new('lab','FONT');c.body=txt;c.font=T.font('LiuJianMaoCao-Regular.ttf');c.size=size;c.align_x=al;c.offset=size*.012;c.resolution_u=5;ob=link(D.objects.new('lab',c));bpy.context.view_layer.update()
    m=D.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()));t=TAN(s);r=V((t.y,-t.x));c0=at(s,o);xs=[v.co.x for v in m.vertices];x0,x1=min(xs),max(xs);b=len(IV);ct,st=math.cos(tilt),math.sin(tilt);bad=0;hh=top(c0)
    for v in m.vertices:
        x,y=v.co.x*ct-v.co.y*st,v.co.x*st+v.co.y*ct;p=c0+r*x+t*y;h=top(p)
        if h is None: bad+=1
        z=zk(h,p,None) if h else .029
        IV.append((p.x,p.y,z+.0005));IT.append(t0+dur*(v.co.x-x0)/(x1-x0));IE.append(0);IH.append((h,p,p))
    for q in m.polygons: IF.append(tuple(b+i for i in q.vertices))
    D.objects.remove(ob);print('## 字',txt,'宽',round(x1-x0,3),'掉出纸外的点',bad,'帧',round(t0),round(t0+dur))
END=ys(-.9)
def road(o,w,a,b,step=.02,**k): n=max(2,int((b-a)/step));stroke([at(a+(b-a)*i/n,o) for i in range(n+1)],w,lambda p:tdraw(near_s(p))+R.uniform(0,.4),**k)
LABS=[(.50,.545),(1.0,1.045),(1.50,1.54),(2.02,2.065),(2.86,2.90)]
def inlab(s): return any(a-.012<s<b+.012 for a,b in LABS)
B0,B1=1.78,S_JCT-.16

for o in(.0135,-.0135):
    road(o,.0011,0,S_JCT-.30,seed=o*100);road(o,.0011,S_JCT+.02,END,seed=o*100+5)
road(.0135,.0011,S_JCT-.30,S_JCT-.02);road(-.0135,.0011,S_JCT-.30,S_JCT-.225)
stroke([(.20-.02,.1365),(.32,.1365),(.3365,.12),(.3365,0)],.0011,lambda p:tdraw(near_s(p)))
stroke([(.20,.1635),(.52,.166)],.0011,lambda p:tdraw(S_JCT-.2+max(0,p.x-.2)));stroke([(.3635,-.0),(.3635,.12),(.38,.1365),(.52,.139)],.0011,tdraw(S_JCT-.05),tdraw(S_JCT+.12))

for k in range(3):
    n=int((END-0)/.02);stroke([at(END*i/n,.0016*nz(i*.23,k*7.7)+(k-1)*.0009) for i in range(n+1)],.00135,0,seed=k*9+2)

s=B0
while s<B1:
    if not inlab(s):
        t0=tdraw(s)
        for o in(.030,-.030):
            c=at(s,o);t=TAN(s);r=V((-t.y,t.x));q=.0042;box=[c+t*q+r*q,c+t*q-r*q,c-t*q-r*q,c-t*q+r*q,c+t*q+r*q];stroke(box,.0008,t0,t0+3,wob=.0004)
            for k in range(4): stroke([c+t*lerp(-q,q,(k+.3)/4)+r*q*.9,c+t*lerp(-q,q,(k+.9)/4)-r*q*.9],.0009,t0+3+k,t0+4+k,wob=.0003)
        stroke([at(s+.001,.026),at(s-.001,.0145)],.0006,t0+4,t0+6);stroke([at(s,-.0145),at(s,-.026)],.0006,t0+5,t0+7)
    s+=.046
for o in(.037,-.037): road(o,.0007,B0-.03,B1+.01,gap=lambda p:inlab(near_s(p)))

for ds in(.14,.36):
    for sg in(1,-1): stroke([at(ds+.012*nz(i*.6,ds*9),sg*lerp(.0135,.1,i/9)) for i in range(10)],.0016,tdraw(ds),tdraw(ds)+7)
for i in range(26):
    ds,o=R.uniform(.165,.335),R.choice((-1,1))*R.uniform(.024,.08)
    if .20<ds<.26 : continue
    l=R.uniform(.008,.016);stroke([at(ds+.0022*math.sin(j*1.5),o+l*(j/8-.5)) for j in range(9)],.0005,tdraw(ds)+R.uniform(2,8),wob=.0002)
for i in range(12): ds=.15+i*.0185;stroke([at(ds,.0135),at(ds+.012,-.0135)],.0005,tdraw(ds)+2,tdraw(ds)+4)

RB=lambda s:B0-.05<s<S_JCT-.1
for sg in(1,-1): road(sg*.062,.0007,.40,S_JCT-.28,gap=lambda p:inlab(near_s(p)))
s=.42;k=0
while s<S_JCT-.24:
    if not any(a-.016<s<b+.02 for a,b in LABS):
        for sg in(1,-1):
            t0=tdraw(s)+R.uniform(0,3);i0=.038 if RB(s) else .0135;kind=R.random();e=.052 if kind<.12 else .105;sk=R.uniform(-.006,.006)
            stroke([at(s,sg*i0),at(s+sk*.5,sg*(i0+e)/2),at(s+sk,sg*e)],.0008,t0,t0+7)
            if kind<.12: stroke([at(s+sk-.006,sg*e),at(s+sk+.006,sg*e)],.0012,t0+7,t0+9)
            elif kind<.45:
                a=at(s-.010,sg*.050);b_=at(s-.010,sg*.078);d=(b_-a).normalized();n_=V((-d.y,d.x));stroke([a,b_],.0005,t0+7,t0+9);stroke([b_-d*.004+n_*.0028,b_,b_-d*.004-n_*.0028],.0005,t0+9,t0+11,wob=.0001)
            if kind>.4:
                for q in range(R.randint(1,3)):
                    a0=s+.010+q*.013;o0=sg*R.choice((.066,.040 if RB(s) else .018));o1=o0+sg*R.uniform(.010,.018);w_=R.uniform(.007,.010)
                    if a0+w_>s+.055 or inlab(a0) or inlab(a0+w_): break
                    stroke([at(a0,o0),at(a0+w_,o0),at(a0+w_,o1),at(a0,o1),at(a0,o0)],.0005,t0+4+q*2,t0+8+q*2,wob=.0003)
                    if R.random()<.55:
                        for z in range(4): stroke([at(a0+w_*z/4,lerp(o0,o1,.05)),at(a0+w_*(z+1)/4,lerp(o0,o1,.95))],.0004,t0+8+q*2+z*.6,wob=.0002)
    s+=R.uniform(.052,.066);k+=1

for y in(-.045,-.235,-.33,-.43,-.70,-.78):
    for sg in(1,-1):
        a=V((.35+sg*.0135,y));b_=V((.35+sg*.088,y+R.uniform(-.012,.012)));t0=tdraw(ys(y))+R.uniform(0,4);stroke([a,a.lerp(b_,.5)+V((0,R.uniform(-.004,.004))),b_],.0009,t0,t0+9)
for x in(.287,.414): stroke([(x+R.uniform(-.004,.004),-.045),(x,-.24)],.0006,tdraw(ys(-.05)),tdraw(ys(-.25)));stroke([(x,-.24),(x+R.uniform(-.01,.01),-.79)],.0006,tdraw(ys(-.24)),tdraw(ys(-.6)))

stroke([(.235,.095),(.285,.092),(.307,.075),(.312,.03)],.0022,250,258);stroke([(.300,.043),(.312,.027),(.323,.045)],.0022,258,262)
def pair(a,b_,s,size,gap=.021,lead=9,dur=9): t0=tdraw(s)-lead;write(a,s,gap,size,'RIGHT',t0,dur);write(b_,s,-gap,size,'LEFT',t0+dur,dur)
for a_,b_,s_,z_,g_ in LABELS: pair(a_,b_,s_,z_,gap=g_)
write('Fulton Fish Market',ys(-.725),0,.032,'CENTER',300,16)

PX=.000125;GW,GH=int(.184/PX),int(.267/PX);rg=np.random.default_rng(2202)
def blur(a,sg):
    n=int(3*sg/PX)+1;k=np.exp(-.5*(np.arange(-n,n+1)*PX/sg)**2);k/=k.sum()
    if len(k)>41:
        q=8;h,w=a.shape;b=a[:h//q*q,:w//q*q].reshape(h//q,q,w//q,q).mean((1,3));n=int(3*sg/PX/q)+1;k=np.exp(-.5*(np.arange(-n,n+1)*PX*q/sg)**2);k/=k.sum()
        b=np.apply_along_axis(lambda r:np.convolve(np.pad(r,n,'edge'),k,'valid'),1,b);b=np.apply_along_axis(lambda r:np.convolve(np.pad(r,n,'edge'),k,'valid'),0,b)
        yy=np.clip((np.arange(h)+.5)/q-.5,0,b.shape[0]-1.001);xx=np.clip((np.arange(w)+.5)/q-.5,0,b.shape[1]-1.001);y0=yy.astype(int);x0=xx.astype(int);fy=(yy-y0)[:,None];fx=(xx-x0)[None]
        return (b[y0][:,x0]*(1-fx)+b[y0][:,x0+1]*fx)*(1-fy)+(b[y0+1][:,x0]*(1-fx)+b[y0+1][:,x0+1]*fx)*fy
    a=np.apply_along_axis(lambda r:np.convolve(np.pad(r,n,'edge'),k,'valid'),1,a);return np.apply_along_axis(lambda r:np.convolve(np.pad(r,n,'edge'),k,'valid'),0,a)
tooth=blur(rg.random((GH,GW)),.00016);tooth=np.clip((tooth-tooth.mean())/tooth.std()*.28+.5,0,1)
DP=np.zeros((GH,GW));GR=np.zeros((GH,GW))
def dig(pts,w,press,dark):
    """render script"""
    P_=np.array(pts);x0,y0=((P_.min(0)-w*4)/PX).astype(int);x1,y1=((P_.max(0)+w*4)/PX).astype(int)+1;x0=max(0,x0);y0=max(0,y0);x1=min(GW,x1);y1=min(GH,y1)
    if x1<=x0 or y1<=y0: return
    La=np.zeros((y1-y0,x1-x0));n=int(w*3/PX)+1
    for i,(a,b) in enumerate(zip(P_[:-1],P_[1:])):
        m=max(1,int(np.hypot(*(b-a))/(w*.45)))
        for j in range(m):
            cx,cy=a+(b-a)*j/m;ix,iy=int(cx/PX)-x0,int(cy/PX)-y0;u0,u1,v0,v1=max(0,ix-n),min(La.shape[1],ix+n+1),max(0,iy-n),min(La.shape[0],iy+n+1)
            if u1<=u0 or v1<=v0: continue
            X=(np.arange(u0,u1)+x0)*PX-cx;Y=(np.arange(v0,v1)+y0)*PX-cy;g=np.exp(-.5*(X[None]**2+Y[:,None]**2)/(w*w))*(1+.35*nz(i*.35,cx*40,w*9e3));La[v0:v1,u0:u1]=np.maximum(La[v0:v1,u0:u1],g)
    DP[y0:y1,x0:x1]+=La*press;t=tooth[y0:y1,x0:x1];GR[y0:y1,x0:x1]=1-(1-GR[y0:y1,x0:x1])*(1-np.clip(La*1.5-.35-(t-.35)*1.3*(1-min(1,press*.5)),0,1)*dark)
r=random.Random(5)
FZ=[]
for i,(mx,my,ml,mw) in enumerate(MARKS):
    y0=my+.024;ln=r.uniform(-.004,.004)
    for q in range(46):
        a=r.gauss(0,.45);a=max(-1,min(1,a));u0,u1=r.uniform(-.01,.10),r.uniform(.88,1.03);pts=[]
        for m in range(40):
            t=lerp(u0,u1,m/39);w=mw*(.36+.64*max(0,t)**.8);pts.append((mx+ln*t+a*w+w*.35*nz(t*3,q*3.1,i*7),y0+ml*t))
        dig(pts,r.uniform(.00022,.00040),r.uniform(.6,1.5)*(1.4 if i==1 else 1),r.uniform(.45,.85))
        if q%2: FZ+=[(p,r.random()) for p in pts[::3]]
    for q in range(9):
        rr=r.uniform(.0012,.0052);pts=[(mx+rr*(1+.2*nz(g*.2,q))*math.cos(g*.45+q),my+rr*(1+.2*nz(g*.2,q+5))*math.sin(g*.45+q)) for g in range(34)];dig(pts,r.uniform(.00025,.0004),r.uniform(.7,1.4),r.uniform(.5,.85));FZ+=[(p,r.random()) for p in pts[::4]]
for q in range(5): dig([(.028+.128*.5*(1+1.12*math.cos(g*.16+q*.7)),.124+.108*(1+.02*q)*math.sin(g*.16+q*.7)) for g in range(int(41+q*2))] if q<2 else [(0,0),(.001,0)],.0003,.5,.55)
band=np.clip(DP/3,0,1);near=blur(band,.0035);wide=blur(band,.010)
Hh=-.00135*DP/(DP+6)+.0021*np.clip(near*1.7,0,1)*(1-band)*(.65+.7*blur(rg.random((GH,GW)),.004)*1.0)+.0016*wide
GR=np.maximum(GR,np.clip(blur(GR,.0016)*.30+blur(GR,.006)*.10,0,.4)*(1-.45*tooth))
AL=np.ones((GH,GW));yy=(np.arange(GH)+.5)*PX;xx=(np.arange(GW)+.5)*PX;RP=[]
for i,ta,tb,hw,of in RIPS:
    mx,my,ml,mw=MARKS[i];y0=my+.024;yc=[];t=np.clip((yy-(y0+ml*ta))/(ml*(tb-ta)),0,1);cx=np.array([mx+of*mw+.0016*nz(v*70,i*3)+.0007*nz(v*320,i*9) for v in yy])
    jl=np.array([.5+.5*nz(v*900,1,i)+.6*nz(v*260,4,i) for v in yy]);jr=np.array([.5+.5*nz(v*900,7,i)+.6*nz(v*260,9,i) for v in yy]);env=np.sin(np.pi*t)**.7*(t>0)*(t<1)
    L_=(xx[None]-cx[:,None]);wl=(hw*env*(.55+jl))[:,None];wr=(hw*env*(.55+jr))[:,None];dl=-L_-wl;dr=L_-wr;din=(dl<0)&(dr<0)&(env[:,None]>.02);dd=np.where(L_<0,dl,dr);e=env[:,None]
    AL[din]=0;Hh+=e*np.where(L_<0,.0034,.0019)*np.exp(-np.clip(dd,0,1)/.0021)*(hw/.0023);GR*=1-.75*e*np.exp(-np.clip(dd,0,1)/.00045)
    for k in range(0,GH,9):
        if env[k]>.05: RP+=[(cx[k]-wl[k,0],yy[k],-1),(cx[k]+wr[k,0],yy[k],1)]
ALs=blur(AL,.00012)
nu,nv=368,534;ix=np.clip((np.arange(nu+1)/nu*GW).astype(int),0,GW-1);iy=np.clip((np.arange(nv+1)/nv*GH).astype(int),0,GH-1);Hs=blur(Hh,.00022);Hm=Hs[iy][:,ix]
def hero_z(u,v):
    p=hero_w(min(max(u,.0001),.1839),min(max(v,.0001),.2669));return own(HERO,V((p.x,p.y)),1)+.0030
def hero_h(u,v): return hero_z(u,v)+Hs[min(GH-1,max(0,int(v/PX))),min(GW-1,max(0,int(u/PX)))]
vs=[];uv=np.zeros(((nu+1)*(nv+1),2),dtype=np.float32)
for j in range(nv+1):
    for i in range(nu+1): p=hero_w(.184*i/nu,.267*j/nv);vs.append((p.x,p.y,hero_z(.184*i/nu,.267*j/nv)+Hm[j,i]));uv[j*(nu+1)+i]=(i/nu,j/nv)
fs=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
me=D.meshes.new('HERO');me.from_pydata(vs,[],fs);li=np.zeros(len(me.loops),dtype=np.int32);me.loops.foreach_get('vertex_index',li);u=me.uv_layers.new();u.data.foreach_set('uv',uv[li].ravel());me.shade_smooth()
im=D.images.new('hero_marks',GW,GH,alpha=False,float_buffer=True,is_data=True);lo=Hh-Hs;im.pixels.foreach_set(np.dstack([GR,np.clip(lo/.0006+.5,0,1),ALs,np.ones_like(GR)]).astype(np.float32).ravel());im.update()
hm=pm.copy();hm.name='hero_paper';me.materials.append(hm);nt=hm.node_tree;n=nt.nodes;L=nt.links;p=n['Principled BSDF'];tx=n.new('ShaderNodeTexImage');tx.image=im;tx.interpolation='Cubic';uvn=n.new('ShaderNodeUVMap');L.new(uvn.outputs[0],tx.inputs[0])
sp=n.new('ShaderNodeSeparateColor');L.new(tx.outputs[0],sp.inputs[0]);src=p.inputs['Base Color'].links[0].from_socket;mx_=n.new('ShaderNodeMix');mx_.data_type='RGBA';L.new(sp.outputs[0],mx_.inputs[0]);L.new(src,mx_.inputs[6]);mx_.inputs[7].default_value=(.030,.031,.036,1);L.new(mx_.outputs[2],p.inputs['Base Color'])
mr=n.new('ShaderNodeMapRange');mr.inputs[3].default_value=.75;mr.inputs[4].default_value=.33;L.new(sp.outputs[0],mr.inputs[0]);L.new(mr.outputs[0],p.inputs['Roughness']);mt=n.new('ShaderNodeMath');mt.operation='MULTIPLY';mt.inputs[1].default_value=.45;L.new(sp.outputs[0],mt.inputs[0]);L.new(mt.outputs[0],p.inputs['Metallic'])
gt=n.new('ShaderNodeMapRange');gt.inputs[1].default_value=.42;gt.inputs[2].default_value=.58;L.new(sp.outputs[2],gt.inputs[0]);L.new(gt.outputs[0],p.inputs['Alpha'])
bp=n.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0006;bp.inputs['Strength'].default_value=.8;L.new(sp.outputs[1],bp.inputs['Height']);L.new(p.inputs['Normal'].links[0].from_socket,bp.inputs['Normal']);L.new(bp.outputs[0],p.inputs['Normal'])
hero=link(D.objects.new('HERO',me));print('## 主角纸',len(vs),'点')
def tube(vs,fs,pts,rad,sides=5):
    b=len(vs);k_=len(pts)
    for i,p in enumerate(pts):
        d=(pts[min(i+1,k_-1)]-pts[max(i-1,0)]).normalized();a=d.cross(V((.31,.94,.12))).normalized();c=d.cross(a);rr=rad*(1 if i<k_-1 else .3)
        for k in range(sides): q=2*math.pi*k/sides;vs.append(p+(a*math.cos(q)+c*math.sin(q))*rr)
    for i in range(k_-1):
        for k in range(sides): j=(k+1)%sides;fs.append((b+i*sides+k,b+i*sides+j,b+(i+1)*sides+j,b+(i+1)*sides+k))
def obj(name,vs,fs,m,smooth=True):
    me=D.meshes.new(name);me.from_pydata([tuple(v) for v in vs],[],fs);me.materials.append(m);
    if smooth: me.shade_smooth()
    return link(D.objects.new(name,me))
fw=K.mat('paper_fibre',(.86,.83,.75),.9);fg=K.mat('paper_fibre_grey',(.22,.22,.23),.8);lead=K.mat('lead',(.030,.031,.036),.36,.4)

for mat_,sel in((fw,.45),(fg,1)):
    vv=[];ff=[]
    for (u_,v_),k in FZ:
        if (k<.45)!=(sel==.45): continue
        for _ in range(2):
            a,b=u_+r.gauss(0,.0011),v_+r.gauss(0,.0011);l=r.uniform(.0006,.0022);p0=hero_w(a,b,hero_h(a,b)-.0001);d=V((r.uniform(-1,1),r.uniform(-1,1),r.uniform(.1,.9))).normalized()*l;c=V((r.uniform(-1,1),r.uniform(-1,1),-.5))*l*.4;tube(vv,ff,[p0,p0+d*.5+c*.3,p0+d+c],r.uniform(.000018,.00004),4)
    if sel==.45:
        for a,b,sd in RP:
            for _ in range(4): l=r.uniform(.0008,.0030);a2,b2=a+sd*.0003,b+r.uniform(-.0006,.0006);p0=hero_w(a2,b2,hero_h(a2,b2)-.0001);d=V((sd*r.uniform(-.2,1.3),r.uniform(-.8,.8),r.uniform(-.2,.8))).normalized()*l;c=V((r.uniform(-1,1),r.uniform(-1,1),-.4))*l*.45;tube(vv,ff,[p0,p0+d*.5+c*.3,p0+d+c],r.uniform(.00002,.00005),4)
    obj('FUZZ',vv,ff,mat_)

vv=[];ff=[]
for q in range(420):
    i=r.choice((0,1,1,2));mx,my,ml,mw=MARKS[i];a,b=mx+r.gauss(0,.010),my+r.uniform(-.01,ml+.035);
    if not(.002<a<.182 and .002<b<.265) or ALs[int(b/PX),int(a/PX)]<.9: continue
    s_=r.uniform(.00008,.00032)*(2.2 if r.random()<.05 else 1);c=hero_w(a,b,hero_h(a,b)+s_*.6);k=len(vv);vv+=[c+V((r.uniform(.6,1.2)*x,r.uniform(.6,1.2)*y,r.uniform(.6,1.2)*z))*s_ for x,y,z in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];ff+=[(k+a_,k+b_,k+c_) for a_,b_,c_ in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
obj('GRIT',vv,ff,lead,False)
def lathe(name,pr,m,seg=20,jag=0):
    vs=[];fs=[]
    for k,(rr,z) in enumerate(pr):
        for i in range(seg): t=2*math.pi*i/seg;vs.append(V((rr*math.cos(t),rr*math.sin(t),z+(jag*nz(math.cos(t)*2,math.sin(t)*2+k,3) if k>=len(pr)-2 else 0))))
    for a in range(len(pr)-1):
        for i in range(seg): j=(i+1)%seg;fs.append((a*seg+i,a*seg+j,(a+1)*seg+j,(a+1)*seg+i))
    return obj(name,vs,fs,m)

def lay(o,u_,v_,h,rz,ry=math.pi/2): p=hero_w(u_,v_);o.location=(p.x,p.y,hero_h(u_,v_)+h);o.rotation_euler=(0,ry,rz)
for u_,v_,ln_,a in((.1065,.128,.0052,.6),(.0815,.098,.0027,-.5),(.117,.176,.0019,2.0)):
    lay(lathe('LEAD',[(.00002,0),(.00035,.0003),(.0010,ln_*.45),(.00108,ln_*.8),(.00108,ln_),(.0007,ln_+.0003),(.00002,ln_+.0002)],lead,20,.0009),u_,v_,.0010,a,math.pi/2+.10)

wood=K.mat('cedar',(.56,.33,.17),.75);paint=K.mat('pencil_green',(.012,.060,.040),.25,0,0,.6);gold=K.mat('pencil_gold',(.75,.52,.20),.28,1)
def shaving(u_,v_,turns,r0,seed,on=True):
    rr=random.Random(seed);n=int(turns*26);vs=[];fs=[]
    for i in range(n+1):
        t=2*math.pi*i/26;w=.0042*(1+.18*nz(i*.5,seed))*min(1,(i+2)/6,(n-i+2)/6);k=1+.10*i/26
        for q in range(4): x=q/3;rad=(r0*.35+w*x)*k;vs.append(V((rad*math.cos(t),rad*math.sin(t),.0010*i/26*1.4+.0026*(1-x)+.0005*math.sin(t*8)*x)))
    for i in range(n):
        for q in range(3): a=i*4+q;fs.append((a,a+1,a+5,a+4))
    o=obj('SHAVING',vs,fs,wood);o.data.materials.append(paint)
    for k,p_ in enumerate(o.data.polygons):
        if k%3==2 : p_.material_index=1
    a=o.modifiers.new('s','SUBSURF');a.levels=0;a.render_levels=1;p=hero_w(u_,v_);h=top(V((p.x,p.y)));z=(hero_h(u_,v_) if h is HERO else zk(h,V((p.x,p.y)),None) if h else .024);o.location=(p.x,p.y,z+.0004);o.rotation_euler=(rr.uniform(-.35,.35),rr.uniform(-.35,.35),rr.uniform(0,6))
for q in((.117,.105,1.5,.004,1),(.068,.150,.8,.005,2),(.122,.205,1.1,.004,3),(.066,.222,1.7,.0035,4),(.020,.090,.9,.005,5),(.165,.235,1.3,.004,6),(.10,.262,.6,.005,7)): shaving(*q)

PL=.128;pr=[];vs=[];fs=[]
for k,(z,rad) in enumerate(((0,.0035),(PL,.0035))):
    for i in range(6): t=math.pi/3*i;vs.append(V((rad*math.cos(t),rad*math.sin(t),z)))
fs=[(i,(i+1)%6,6+(i+1)%6,6+i) for i in range(6)]+[tuple(range(6))[::-1]]
pen=obj('PENCIL',vs,fs,paint,False);a=pen.modifiers.new('b','BEVEL');a.width=.0005;a.segments=3
cone=lathe('PENCIL_CONE',[(.0034,PL-.0006),(.0030,PL+.003),(.0012,PL+.0135),(.0011,PL+.0142)],wood,40,.0004);tip=lathe('PENCIL_TIP',[(.00112,PL+.013),(.00105,PL+.0148),(.0006,PL+.0152),(.00002,PL+.0150)],lead,20,.0006);fer=lathe('PENCIL_FERRULE',[(.0030,-.001),(.0037,0),(.0037,.004),(.0035,.005),(.0037,.006),(.0037,.011),(.0034,.012)],gold,40);er=lathe('PENCIL_RUBBER',[(.00002,-.006),(.0026,-.0056),(.0032,-.004),(.0032,0)],K.mat('rubber',(.55,.20,.17),.85),30)
for o in(cone,tip,fer,er): o.parent=pen
p=hero_w(.168,.255);pen.location=(p.x,p.y,.0350);pen.rotation_euler=(math.pi/2,0,math.pi-.10)

me=D.meshes.new('MAP_INK');me.from_pydata(IV,[],IF);me.shade_smooth();me.attributes.new('tdraw','FLOAT','POINT').data.foreach_set('value',IT);me.attributes.new('edge','FLOAT','POINT').data.foreach_set('value',IE);me.materials.append(pencil('graphite'));ink=link(D.objects.new('MAP_INK',me));ink.visible_shadow=False
def inkair(g):
    out=[]
    for v,(h,p,c) in zip(IV,IH):
        if h is None: out.append(v[2]);continue
        def q(gg): z=zk(h,p,gg);return z if z is not None else zk(h,c,gg)
        out.append(v[2]+q(g)-q(None))
    return out
air(ink,IV,inkair);print('## 墨',len(IV),'点')

