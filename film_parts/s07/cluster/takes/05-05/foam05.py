"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector as V
import mess
D=bpy.data
FL=[(.2257,.0282),(.2250,.0290),(.2175,.0297),(.2100,.0304),(.1950,.0317),(.1800,.0326),(.1650,.0332),(.1500,.0328),(.1350,.0312),(.1200,.0281),(.1050,.0230),(.0975,.0194),(.0900,.0141),(.0825,.0098),(.0750,.0058),(.0675,.0043),(.0600,.0039),(.0450,.0036),(.0300,.0036),(.0225,.0038),(.0150,.0048),(.0075,.0086),(.0045,.0190),(.0035,.0320)]
BO=[(.3150,.0100),(.3145,.0150),(.3000,.0177),(.2900,.0172),(.2800,.0175),(.2700,.0182),(.2600,.0198),(.2500,.0225),(.2400,.0250),(.2300,.0286),(.2200,.0320),(.2100,.0345),(.2000,.0375),(.1800,.0410),(.1500,.0425),(.0100,.0430)]
def material():
    m=D.materials.get('香槟沫_LOOK')
    if m:return m
    m=D.materials.new('香槟沫_LOOK');m.use_nodes=True;nt=m.node_tree;X=nt.nodes;L=nt.links.new;b=X['Principled BSDF'];I=b.inputs;I['Base Color'].default_value=(.95,.86,.62,1);I['Roughness'].default_value=.22;I['IOR'].default_value=1.33;I['Subsurface Weight'].default_value=1;I['Subsurface Scale'].default_value=.004;I['Subsurface Radius'].default_value=(1,.8,.45)
    tc=X.new('ShaderNodeTexCoord');p=None;cav=None
    for k,(s,st) in enumerate(((620,.55),(1500,.45))):
        w=X.new('ShaderNodeTexVoronoi');w.inputs['Scale'].default_value=s;L(tc.outputs['UV'],w.inputs['Vector']);u=X.new('ShaderNodeBump');u.invert=True;u.inputs['Strength'].default_value=st;u.inputs['Distance'].default_value=.6/s;L(w.outputs['Distance'],u.inputs['Height'])
        if p:L(p,u.inputs['Normal'])
        else:cav=w.outputs['Distance']
        p=u.outputs[0]
    L(p,I['Normal']);r=X.new('ShaderNodeMapRange')
    for i,v in((1,.2),(2,.9),(3,1.),(4,.62)):r.inputs[i].default_value=v
    L(cav,r.inputs[0]);mx=X.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.62,.44,.18,1);mx.inputs[7].default_value=(.97,.90,.70,1);L(r.outputs[0],mx.inputs[0]);L(mx.outputs[2],I['Base Color']);return m
def runner(name,parent,prof,rin,cap,tongues,skirt,frames,seed,thick=1.):
    """render script"""
    r=np.random.default_rng(seed);nT,nC,nO=120,12,78;th=np.arange(nT)*2*np.pi/nT;P=np.array(prof);d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];tz=np.gradient(P[:,0],d);tr=np.gradient(P[:,1],d);rim=P[0,0]
    def pat(k):
        a=r.normal(0,1,(k,));b=r.integers(2,9,k);c=r.uniform(0,6.28,k);e=r.uniform(120,420,k);return a,b,c,e
    a,b,c,e=pat(26);jag=sum(r.normal(0,.5)*np.sin(th*k+r.uniform(0,6.28)) for k in range(3,17))*.0011;ph=r.uniform(0,6.28,40)
    def ns(TH,S_):return sum(a[i]*np.sin(b[i]*TH+c[i]+S_*e[i]) for i in range(26))/5.
    out=[]
    for f in frames:
        t=(f-1)/30;cz=cap(t);A=np.maximum(0,skirt(t)+jag*min(1,skirt(t)/.004))
        for ang,wd,ln,t0,tau in tongues:
            if t<=t0:continue
            dl=np.angle(np.exp(1j*(th-ang-.10*np.sin(t*.5+ang))));A=np.maximum(A,ln*(1-math.exp(-(t-t0)/tau))*np.exp(-(np.abs(dl)/wd)**2.6))
        ez=min(cz,rim);ri=np.full(nT,rin(ez));V_=[(np.zeros(1),np.zeros(1),np.full(1,cz+.0022))]
        for j in range(1,nC+1):
            q=j/nC;R_=ri*q;z=cz+.0024*(1-q**2.2)-(cz-ez)*q**6+.00035*ns(th,np.full(nT,q*.05+t*.004))*(1-q**8);V_.append((R_*np.cos(th),R_*np.sin(th),z))
        over=1. if cz>rim-.003 else 0.
        for j in range(1,nO+1):
            q=j/nO;s=A*q;z=np.interp(s,d,P[:,0]);R_=np.interp(s,d,P[:,1]);nz=-np.interp(s,d,tr);nr=np.interp(s,d,-tz);nn=np.hypot(nz,nr)+1e-9;nz=np.abs(nz)/nn*np.where(s<.002,1,np.sign(nz));nr/=nn
            fr=np.clip(A-s,0,None);rnd=np.sqrt(np.clip(1-np.clip(1-fr/.0035,0,1)**2,0,1));th_=thick*(.0009+.0013*np.exp(-s/.012)+.0016*np.exp(-((fr-.005)/.0055)**2)*np.clip(A/.02,0,1))*rnd*(1+.28*ns(th,s-t*.006));nar=np.clip(R_/.012,.35,1);h=np.maximum(th_*nar,.00005*(rnd>0));h=np.where(A<1e-4,0,h);R2=R_+nr*h;z2=z+nz*h
            V_.append((R2*np.cos(th),R2*np.sin(th),z2))
        out.append(np.stack([np.concatenate([v[i] for v in V_]) for i in range(3)],1))
    X=np.array(out);rows=nC+nO;F=[(0,1+i,1+(i+1)%nT) for i in range(nT)]
    for j in range(rows-1):
        b0=1+j*nT;F+=[(b0+i,b0+nT+i,b0+nT+(i+1)%nT,b0+(i+1)%nT) for i in range(nT)]
    me=D.meshes.new(name);me.from_pydata(X[0].tolist(),[],F);me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(material());uv=me.uv_layers.new(name='UVMap');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi)
    y=np.maximum(vi-1,0);row=y//nT;col=y%nT;U=np.where(row<nC,np.cos(th[col])*(row+1)/nC*.028,.1+col/nT*.19);W=np.where(row<nC,np.sin(th[col])*(row+1)/nC*.028,(row-nC)*.0021);W[vi==0]=0;U[vi==0]=0
    ls=np.empty(len(F),int);me.polygons.foreach_get('loop_start',ls);lt=np.empty(len(F),int);me.polygons.foreach_get('loop_total',lt)
    pi_=np.repeat(np.arange(len(F)),lt);mx=np.maximum.reduceat(np.where(row>=nC,col,0),ls);U=np.where((row>=nC)&(mx[pi_]==nT-1)&(col==0),.1+.19,U)
    uv.data.foreach_set('uv',np.stack([U,W],1).astype(np.float32).ravel());o=mess.link(D.objects.new(name,me));o.parent=parent;mess.absolute(o,X,frames);return o
def flutes(R,N):
    F=np.arange(1,N+4,3);rin=lambda z:float(np.interp(z,[.09,.105,.12,.135,.15,.165,.18,.195,.21,.2257],[.0102,.0201,.0259,.0294,.0310,.0315,.0310,.0300,.0288,.0275]))-.0002
    for i in range(3):
        r,w=R.flute(i);z0=.1975+.0003*i;t1=(1.0,1.9,.75)[i];up=lambda t,a,k:1-math.exp(-max(0,t-a)/k)
        def cap(t,z0=z0,t1=t1,i=i):
            x=z0+.004+.036*up(t,t1,.42)-.020*up(t,t1+2.6,2.2)-.004*up(t,6.6,2.)
            if t>9.34:x=max(x,x+(.232-x)*up(t,9.34,.16))
            return min(x,.2325)
        def skirt(t,t1=t1,cap=cap):return max(0,.006*up(t,t1+.55,.5)+.012*up(t,9.44,.35))
        rn=random.Random(40+i);base=(-.75,.4,1.9)[i];K=[(base,.34,.168,t1+.60,1.5),(base+1.5,.26,.095,t1+1.0,1.3),(base-1.3,.22,.060,t1+.8,1.),(base+3.0,.30,.125,t1+1.5,1.7),(base+.62,.30,.150,9.46,.40),(base-.75,.26,.120,9.50,.45),(base+2.2,.24,.10,9.52,.5)]
        a0=r.rotation_quaternion.to_euler().z if r.rotation_mode=='QUATERNION' else r.rotation_euler.z;K=[(k[0]-a0,*k[1:]) for k in K];runner(f'沫_杯{i}',r,FL,rin,cap,K,skirt,F,50+i)
def bottle(N,tc):
    r=D.objects['BOTTLE_root'];F=np.arange(1,N+4,3);up=lambda t,a,k:1-math.exp(-max(0,t-a)/k)
    runner('沫_瓶',r,BO,lambda z:.0082,lambda t:.300+(.0235 if t>tc else 0)*up(t,tc,.05)-.010*up(t,tc+2.5,2.),[(-.4,.5,.20,tc+.05,.55),(1.2,.4,.13,tc+.10,.6),(2.6,.4,.17,tc+.08,.7),(4.2,.45,.10,tc+.12,.5)],lambda t:.018*up(t,tc+.02,.15),F,77,1.8)

    rn=random.Random(9);n=90;f0=int(tc*30)+1;fr=list(range(f0,f0+34));bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);ic=bpy.context.object;vv=np.array([v.co[:] for v in ic.data.vertices]);ff=[tuple(p.vertices) for p in ic.data.polygons];D.objects.remove(ic);p0=np.array([.042,-1.028,.775]);X=[]
    pr=[(rn.gauss(-.3,.55),rn.gauss(.35,.55),rn.uniform(1.2,5.2),rn.uniform(.0009,.0030),rn.uniform(0,.12)) for _ in range(n)]
    for f in fr:
        t=(f-1)/30-tc;A=[]
        for vx,vy,vz,s,dl in pr:
            u=t-dl;q=0 if u<=0 else 1;u=max(0,u);k=(1-math.exp(-2.2*u))/2.2;p=p0+np.array([vx*k,vy*k,(vz+9.81/2.2)*k-9.81*u/2.2]);z=.462 if -.42<p[0]<1.16 and p[1]<-.83 else .028
            if p[2]<z:p[2]=z;q=.25
            A.append(vv*s*q+p)
        X.append(np.concatenate(A))
    m=D.materials.new('酒星_LOOK');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.98,.90,.62,1);b['Roughness'].default_value=.05;b['Transmission Weight'].default_value=.85;b['IOR'].default_value=1.34
    me=D.meshes.new('酒星');k=len(vv);me.from_pydata(X[0].tolist(),[],[tuple(a+i*k for a in f) for i in range(n) for f in ff]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);o=mess.link(D.objects.new('酒星',me));mess.absolute(o,np.array(X),fr)
    for path in('hide_render','hide_viewport'):mess.fcset(o,path,[1.,0.,1.],[1,f0,f0+34],0)
