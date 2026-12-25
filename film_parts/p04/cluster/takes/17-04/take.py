
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
import numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.join(HERE,'kit')); import ivory_cloth as ic,rosary
start(300,cart_dressed=True,lid=1.0)
ONS=[4.0,5.6,7.2,8.8];ON=.9
hide(D.collections['白大褂铺车'].all_objects)
MR=ob('MATTRESS_ROOT');MR.parent=None;MR.location=(1.03,6.3,.476);MR.rotation_euler=(0,0,.004);upd()

EX,ZT,RB=1.264,.772,.016
CALM=[(6.15,.07,.55),(6.36,.05,.8),(6.985,.11,.9)]
class Coat:
    def __init__(c,y0,y1,L,seed,zo,lam=.15):
        c.y0,c.y1,c.L,c.zo=y0,y1,L,zo;r=np.random.RandomState(seed);c.ph=r.rand(8)*6.28;c.lam=lam;c.seed=seed
        a=r.rand(16)*np.pi;k=r.uniform(14,60,16);c.w=[(k[i]*np.cos(a[i]),k[i]*np.sin(a[i]),r.rand()*6.28,r.uniform(.3,1)/(k[i]/25)) for i in range(16)]
    def P(c,v,s,sw=0):
        v,s=np.broadcast_arrays(np.asarray(v,float),np.asarray(s,float));q=RB*np.pi/2
        a=np.clip(s/RB,0,np.pi/2);x=EX+np.minimum(s,0)+RB*np.sin(a);z=ZT+c.zo-RB*(1-np.cos(a))-np.maximum(s-q,0)
        h=np.maximum(s-.012,0);g=np.clip(h/.26,0,1)**.75
        for m,w,k in CALM: g=g*(1-k*np.exp(-((v-m)/w)**2))
        p=2*np.pi*v/c.lam+1.1*np.sin(v*11+c.ph[0])+.6*np.sin(v*27+c.ph[1])+h*1.6*np.sin(c.ph[2]+v*5)
        x=x+c.zo+.004*np.clip(h/.05,0,1)+g*.034*((1+np.sin(p))/2)**1.5;y=v+g*.011*np.cos(p)
        cr=0
        for i,(kx,ky,f,am) in enumerate(c.w):
            u=np.sin(kx*v+ky*s+f+1.3*np.sin(v*7+s*5+i));cr=cr+am*(u if i%2 else 1.3*(1-np.abs(u))**4)
        cr=cr*.0008;hang=np.clip((s-0)/q,0,1);x=x+cr*hang;z=z+cr*(1-hang)
        k=(h/.3)**2*(.7+.3*np.sin(v*9+c.seed));x=x+sw*.022*k;y=y+sw*.006*h/.3
        return np.stack([x,y,z],-1)
    def N(c,v,s,sw=0,e=.0025):
        v=np.asarray(v,float);s=np.asarray(s,float);n=np.cross(c.P(v+e,s,sw)-c.P(v-e,s,sw),c.P(v,s-e,sw)-c.P(v,s+e,sw));n=n/np.linalg.norm(n,axis=-1,keepdims=True);return n*np.sign(n[...,0:1]+n[...,2:3]+1e-9)
def grid_faces(a,b,closed=False):
    i=np.arange(a-1)[:,None];j=np.arange(b if closed else b-1)[None];k=(j+1)%b;return np.stack(np.broadcast_arrays(i*b+j,(i+1)*b+j,(i+1)*b+k,i*b+k),-1).reshape(-1,4).tolist()
SW=[]
def obj(name,fn,faces,m,solid=0,smooth=True):
    V=fn(0).reshape(-1,3);o=mesh(name,V.tolist(),faces,m,smooth=smooth);W=fn(1).reshape(-1,3)
    o.shape_key_add(name='Basis');k=o.shape_key_add(name='sway');k.slider_min=-2;k.slider_max=2;k.data.foreach_set('co',W.astype('f').ravel());SW.append(k)
    if solid: q=o.modifiers.new('s','SOLIDIFY');q.thickness=solid;q.offset=-1
    return o

def cotton(name,col,stain):
    m=mat(name,col,.9);t=m.node_tree;N,L=t.nodes.new,t.links.new;p=t.nodes['Principled BSDF'];g=N('ShaderNodeNewGeometry')
    w=[]
    for r in(.72,-.0):
        mp=N('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(r+.78,0,0);L(g.outputs['Position'],mp.inputs['Vector']);u=N('ShaderNodeTexWave');u.bands_direction='Y';u.inputs['Scale'].default_value=260 if r else 190;u.inputs['Distortion'].default_value=1.2;u.inputs['Detail'].default_value=2;L(mp.outputs[0],u.inputs['Vector']);w.append(u)
    a=N('ShaderNodeMath');a.operation='ADD';L(w[0].outputs[1],a.inputs[0]);L(w[1].outputs[1],a.inputs[1])
    b=N('ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.0004;L(a.outputs[0],b.inputs['Height']);L(b.outputs[0],p.inputs['Normal'])
    n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=7;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.65;L(g.outputs['Position'],n.inputs['Vector']);r=N('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.5;r.color_ramp.elements[0].color=(*col,1);r.color_ramp.elements[1].position=.78;r.color_ramp.elements[1].color=(*stain,1);L(n.outputs[0],r.inputs[0]);L(r.outputs[0],p.inputs['Base Color'])
    p.inputs['Sheen Weight'].default_value=.15;return m
CA=cotton('cotton_a',(.47,.48,.475),(.34,.32,.27));CB=cotton('cotton_b',(.52,.52,.505),(.39,.36,.30));CC=cotton('cotton_c',(.46,.475,.485),(.36,.33,.29))
TH=mat('thread',(.50,.50,.47),.8);BT=mat('button',(.70,.67,.60),.28,coat=.5);DK=mat('dark',(.03,.03,.03),.6);INK=mat('pen',(.015,.03,.10),.3,coat=.6);STEEL=mat('oldsilver',(.42,.40,.36),.35,metal=1)
def sheet(c,m):
    nv=int((c.y1-c.y0)/.0045);s=np.concatenate([np.linspace(-.74,-.12,30,endpoint=False),np.arange(-.12,c.L,.0045)]);v=np.linspace(c.y0,c.y1,nv);Vv,Ss=np.meshgrid(v,s,indexing='ij')
    Ss=np.where(Ss>.1,.1+(Ss-.1)*(1+.05*np.sin(Vv*9+c.seed)+.02*np.sin(Vv*31)),Ss);c.end=lambda u:.1+(s[-1]-.1)*(1+.05*np.sin(u*9+c.seed)+.02*np.sin(u*31))
    obj('coat',lambda sw:c.P(Vv,Ss,sw),grid_faces(*Vv.shape),m,solid=.0012)
def patch(c,v0,v1,s0,s1,m,off=.0022,bulge=0,opentop=False,skew=0):
    a=max(6,int(abs(v1-v0)/.003));b=max(6,int(abs(s1-s0)/.003));A,B=np.meshgrid(np.linspace(0,1,a),np.linspace(0,1,b),indexing='ij');V=v0+(v1-v0)*A+skew*B;S=s0+(s1-s0)*B
    e=np.minimum(np.minimum(A,1-A)*abs(v1-v0),(1-B if opentop else np.minimum(B,1-B))*abs(s1-s0));H=off*np.clip(e/.0016,-.2,1)**.5 if 0 else off*np.sqrt(np.clip(e/.0016,0,1))-.0004;H=H+bulge*np.sin(np.pi*A)**.7*np.cos(np.pi/2*B)**.6*(1 if bulge else 0)
    obj('patch',lambda sw:c.P(V,S,sw)+c.N(V,S,sw)*H[...,None],grid_faces(a,b),m)
def stitches(c,pts,off=.0024,step=.0036):
    """render script"""
    q=[]
    for (a,b),(d,e) in zip(pts,pts[1:]):
        n=max(1,int(math.hypot(d-a,e-b)/step))
        for i in range(n): u=(i+.5)/n;q.append((a+(d-a)*u,b+(e-b)*u,(d-a)/math.hypot(d-a,e-b),(e-b)/math.hypot(d-a,e-b)))
    q=np.array(q);l=step*.33;fc=[]
    def fn(sw):
        out=[]
        for sg,wd,hh in((-1,0,0),(-.5,1,1),(.5,1,1),(1,0,0)):
            for sd in(-1,1):
                v=q[:,0]+q[:,2]*l*sg-q[:,3]*.00032*sd*max(wd,.4);s=q[:,1]+q[:,3]*l*sg+q[:,2]*.00032*sd*max(wd,.4);o=off if not callable(off) else off(v,s);out.append(c.P(v,s,sw)+c.N(v,s,sw)*(o-.0002+.0005*hh))
        return np.stack(out,1)
    for i in range(len(q)):
        for k in range(3): fc.append([i*8+2*k,i*8+2*k+1,i*8+2*k+3,i*8+2*k+2])
    obj('stitch',fn,fc,TH)
def lathe(prof,n=28):
    a=np.linspace(0,2*np.pi,n,endpoint=False);return np.array([[r*np.cos(t),r*np.sin(t),z] for r,z in prof for t in a]),grid_faces(len(prof),n,True)
def stick(c,v,s,off,parts,rot=0,key='btn'):
    """render script"""
    def fr(sw):
        p=c.P(v,s,sw);n=c.N(v,s,sw,.008);t=np.array([0,1,0.])-n*n[1];t/=np.linalg.norm(t);b=np.cross(n,t);R=np.stack([t*math.cos(rot)+b*math.sin(rot),-t*math.sin(rot)+b*math.cos(rot),n]);return p+n*off,R
    for V,Fa,m in parts: obj(key,lambda sw,V=V:(lambda p,R:V@R+p)(*fr(sw)),Fa,m)
def box(x0,x1,y0,y1,z0,z1): return np.array([[x,y,z] for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]),[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
def button(c,v,s,off,rot,r=.0088):
    P,Fa=lathe([(0.0001,.0016),(r*.55,.0016),(r*.66,.0019),(r*.74,.0029),(r*.88,.0032),(r*.97,.0026),(r,.0014),(r*.93,.0002),(r*.3,-.0004)]);pr=[(P,Fa,BT)]
    for i in range(4):
        a=math.pi/4+i*math.pi/2;h,f=lathe([(.00001,.00172),(.00085,.00172)],10);h=h+np.array([math.cos(a)*.0021,math.sin(a)*.0021,0]);pr.append((h,f,DK))
    for sg in(1,-1):
        bx,f=box(-.0023,.0023,-.0003,.0003,.0017,.0023);a=sg*math.pi/4;R=np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]]);pr.append((bx@R,f,TH))
    stick(c,v,s,off,pr,rot)
A=Coat(5.27,5.93,.33,3,.000,.17);B=Coat(5.84,6.66,.42,8,.004,.16);C=Coat(6.58,7.37,.36,21,.000,.145)
for c,m in((A,CA),(B,CB),(C,CC)): sheet(c,m)
for c,m in((A,CA),(B,CB),(C,CC)):
    u=np.linspace(c.y0+.001,c.y1-.001,160);nb=9;U,K=np.meshgrid(u,np.linspace(0,1,nb),indexing='ij');SS=c.end(U)-.024*(1-K)+.0012*np.sin(K*np.pi);H=.0016*np.sqrt(np.clip(np.minimum(K*4,1),0,1))
    obj('hem',lambda sw,c=c,U=U,SS=SS,H=H:c.P(U,SS,sw)+c.N(U,SS,sw)*H[...,None],grid_faces(*U.shape),m);w=np.linspace(c.y0+.004,c.y1-.004,60);stitches(c,[(a,float(c.end(a))-.0205) for a in w],.0016)

patch(B,6.335,6.385,-.12,B.L-.004,CB,.0024);stitches(B,[(6.3405,-.03),(6.3405,B.L-.03)]);stitches(B,[(6.379,-.03),(6.379,B.L-.03)])
R=random.Random(5)
for s in(.045,.135,.225,.315): button(B,6.36,s,.0024,R.uniform(-.5,.5))

patch(B,6.455,6.595,.075,.225,CB,.0024,bulge=.009,opentop=True,skew=.006)
stitches(B,[(6.4595,.08),(6.4655,.2205),(6.596,.2205),(6.5905,.08)],.0026)
pv,pf=lathe([(.0001,.0),(.0036,.0),(.0042,.001),(.0043,.047),(.0030,.049),(.0030,.07)],16);pv=pv[:,[0,2,1]]*np.array([1,-1,1]);cl,cf=box(-.0011,.0011,-.044,-.006,.0043,.0056)
stick(B,6.553,.098,.0042,[(pv+np.array([0,.050,0]),[f[::-1] for f in pf],INK),(cl+np.array([0,.052,0]),cf,STEEL)],.13)

def tube(c,vc,s,hw,th,m,name):
    n=64;a=np.linspace(0,2*np.pi,n,endpoint=False);ca,sa=np.cos(a),np.sin(a);X=np.sign(ca)*np.abs(ca)**.8;Z=np.sign(sa)*np.abs(sa)**.75
    s=np.asarray(s)[:,None];vc=np.asarray(vc)[:,None];hw=np.asarray(hw)[:,None];th=np.asarray(th)[:,None]
    wr=1+.30*np.sin(s*95+2.2*X+1.2*np.sin(s*31))*np.clip(Z,0,1)+.16*np.sin(s*170-3.1*X+1)*np.clip(Z,0,1);V=vc+hw*X;S_=s+.010*X*X*0+.004*np.sin(X*3)
    obj(name,lambda sw:c.P(V,S_,sw)+c.N(V*0+vc,S_,sw,.02)*(th*(1+Z)*wr+.0012)[...,None],grid_faces(len(s),n,True),m)
u=np.linspace(0,1,90);sl=.285;vs=6.955+.05*u**2-.012*np.sin(u*7)
tube(C,vs,-.05+(sl+.05)*u,.074-.013*u,.0035+.0085*np.clip(u*3,0,1)+.002*u,CC,'sleeve')
k=np.array([0,.001,.012,.03,.05,.066,.0745,.0765,.0745,.06,.035]);g=np.array([.0,1,1.05,1.06,1.07,1.08,1.075,1.03,.95,.93,.93]);uu=np.clip((sl-.066+k+.05)/(sl+.05),0,1);vq=np.interp(uu,u,vs)
kk=[];
for i in range(len(k)-1): kk+=list(np.linspace(i,i+1,5,endpoint=False))
kk=np.array(kk+[len(k)-1]);ip=lambda y:np.interp(kk,np.arange(len(k)),y)
tube(C,ip(vq),ip(sl-.066+k),.0625*ip(np.maximum(g,.985)),.0140*ip(np.maximum(g,.93)),CC,'cuff')
button(C,float(vq[3])+.034,sl-.036,.0305,.4,.0075)
def swkeys(k,amp,per,tau,ph,end=9,step=2):
    for f in range(1,int(end*30),step): t=(f-1)/30;k.value=amp*math.exp(-t/tau)*math.cos(2*math.pi*t/per+ph);k.keyframe_insert('value',frame=f)
for k_ in SW: swkeys(k_,.55,1.25,2.2,.4)

M=ob('MATTRESS');n=len(M.data.vertices);co=np.empty(n*3,'f');M.data.vertices.foreach_get('co',co);co=co.reshape(-1,3);zz=(co[:,2]-co[:,2].min())/np.ptp(co[:,2])
if not M.data.shape_keys: M.shape_key_add(name='Basis')
k_=M.shape_key_add(name='puff');d=co.copy();d[:,2]+=zz*(1-np.exp(-((co[:,1]+.16)/.2)**2))*.007*(1+.6*np.sin(co[:,1]*9)*np.cos(co[:,0]*13));k_.data.foreach_set('co',d.ravel())
for f in range(1,150,4): k_.value=math.exp(-(f-1)/42);k_.keyframe_insert('value',frame=f)

def slab():
    n=2200;a=np.linspace(0,2*np.pi,n,endpoint=False);X=np.sign(np.cos(a))*np.abs(np.cos(a))**.08;Y=np.sign(np.sin(a))*np.abs(np.sin(a))**.04;V=[]

    P=np.stack([X*.262,Y*.958],-1);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]),axis=0),axis=1))];u=np.linspace(0,l[-1],n,endpoint=False);Q=np.vstack([P,P[:1]]);P=np.stack([np.interp(u,l,Q[:,i]) for i in(0,1)],-1)
    T_=np.roll(P,-3,0)-np.roll(P,3,0);T_/=np.linalg.norm(T_,axis=1,keepdims=True)+1e-9;No=np.stack([T_[:,1],-T_[:,0]],-1);No*=np.sign((No*P).sum(1))[:,None]
    ga=np.sin(u*330+2.2*np.sin(u*23)+1.7*np.sin(u*61))*(.6+.4*np.sin(u*37+1));lo=np.sin(u*9+1)+.6*np.sin(u*21)
    for q in np.linspace(0,1,15):
        z=.7655+.0435*q;o=.0105*np.sin(np.pi*(.08+.84*q))**.8+.0012*lo*np.sin(np.pi*q)+.0011*ga*(.35+.65*abs(2*q-1));V.append(np.c_[P+No*o[:,None]+np.array([1.03,6.3]),z+.0012*lo])
    o=mesh('mattress_side',np.concatenate(V).tolist(),grid_faces(15,n,True),D.materials['S16_velvet_ivory']);ic.dress(o,'crepe')
    c=[];rr=.0021
    for k in range(10): b_=2*np.pi*k/10;c.append(np.c_[P+No*(.0045+rr*np.cos(b_)+.0012*lo[:,None]*0),np.full(n,.8085)+.0012*lo+rr*np.sin(b_)+.0004*np.sin(u*900+b_)])
    o=mesh('mattress_piping',np.concatenate(c).tolist(),grid_faces(10,n,True)+[[9*n+i,9*n+(i+1)%n,(i+1)%n,i] for i in range(n)],D.materials['S16_velvet_ivory']);ic.dress(o,'crepe')
slab()

upd();dg=bpy.context.evaluated_depsgraph_get();e=M.evaluated_get(dg).to_mesh();MB=BVHTree.FromPolygons([M.matrix_world@v.co for v in e.vertices],[tuple(p.vertices) for p in e.polygons])
def mz(x,y): h=MB.ray_cast(Vector((x,y,2)),Vector((0,0,-1)));return h[0].z if h[0] else None
xe=max(x/1000 for x in range(1250,1330) if mz(x/1000,6.15));ze=mz(xe-.012,6.15);print('#mattress edge',xe,ze)
R_=rosary.over_edge((xe,6.15,ze),(1,0,0),[M,ob('mattress_side')],hang=.074,depth=.255,swing=dict(t=-.35,amp=.014,tau=2.8),cache=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets','rosary.json'));print('#rosary period',R_.period,'lowest',min(o.matrix_world.translation.z for o in R_.objs))
ic.upgrade(shape=False)
for c_ in list(D.objects):
    if c_.type=='MESH' and c_.data.materials and c_.data.materials[0] and c_.data.materials[0].name.startswith('S17_cotton_'):
        me=c_.data;n=len(me.vertices);q=np.empty(n*3,'f');me.vertices.foreach_get('co',q);me.attributes.new('kit_rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',q)
for i,n_ in enumerate(('S17_cotton_a','S17_cotton_b','S17_cotton_c')): ic.cotton_mat(n_,i+3,True,into=D.materials[n_])
for n_ in ('S17_cotton_a','S17_cotton_b','S17_cotton_c'):
    for q in D.materials[n_].node_tree.nodes:
        if q.type=='BUMP' and q.inputs['Distance'].default_value>.0008: q.inputs['Strength'].default_value=.17
        if q.type=='MATH' and q.operation=='MULTIPLY':
            for v_,w_ in((.42,.09),(.24,.05)):
                if not q.inputs[1].is_linked and abs(q.inputs[1].default_value-v_)<1e-4: q.inputs[1].default_value=w_

ic.dress(ob('VELVET_SHEET'),'velvet',slots=('KIT_velvet_VELVET_SHEET',),name='S17_velvet_flat',flip=-1,off=(.37,.55),thin=.14,shade=.28)
ic.velvet_glow((-1.55,6.0,.961),(.080,.165),ic.ring_keys(ONS,ON),gaps=(-1.6088,-1.4672),strength=1.7,leak=.78)
def flat(nm,c): i=D.images.new(nm,8,8,float_buffer=True);i.generated_color=(*c,1);i.colorspace_settings.name='Non-Color';return i
FL={'ivory_cloth_nap':flat('S17_nap_even',(.47,.66,.80)),'ivory_cloth_stain':flat('S17_stain_none',(.03,0,0))}
for m_ in ob('VELVET_SHEET').data.materials:
    for q in m_.node_tree.nodes:
        if q.type=='TEX_IMAGE' and q.image:
            for k in FL:
                if k in os.path.basename(q.image.filepath): q.image=FL[k]

dim([(0,.085),(4.3,.085),(4.5,.062),(5.3,.06),(5.5,.04),(6.4,.038),(6.65,.022),(10,.018)])
def fade(o,ks):
    l=o.data;e0=l.energy
    for t_,v in ks: l.energy=e0*v;l.keyframe_insert('energy',frame=F(t_))
fade(area((1.72,5.28,1.04),(1.29,6.25,.70),.10,4.8,(1,.89,.75),'cart_warm',110),((0,1),(3.8,1),(6,.25),(7.5,.05)))
fade(area((.15,6.75,1.75),(1.2,6.2,.80),.35,2.6,(.66,.83,1),'cart_cold',90),((0,1),(4.4,1),(6,.2)))
fade(area((-.55,4.55,1.75),(-1.5,6.45,1.0),.22,10,(1,.89,.75),'casket_warm',80),((0,.8),(4.6,1),(6,.8),(7.2,.42),(8.4,.24),(10,.13)))
motes((1.45,6.3,.85),(.5,1.0,.4),30,r=(.0002,.0004),emit=.02)

camera([dict(t=0,p=(1.98,5.98,.64),at=(1.31,6.14,.657),mm=43,f=5.0,focus=(xe,6.15,.70)),
 dict(t=1.6,p=(1.94,6.13,.66),at=(1.31,6.17,.658),mm=43,focus=(xe,6.15,.70)),
 dict(t=3.0,p=(1.90,6.44,.74),at=(1.30,6.40,.680),mm=43,focus=(1.30,6.40,.70)),
 dict(t=3.8,p=(1.80,6.96,.90),at=(.85,6.86,.82),mm=41,f=4.5,focus=(1.14,6.95,.80)),
 dict(t=4.6,p=(1.45,7.45,1.12),at=(-.45,6.98,.92),mm=40,f=4.0,focus=(-.55,7.0,1.0)),
 dict(t=5.5,p=(.35,7.74,1.45),at=(-1.47,6.65,.99),mm=38,focus=(-1.2,6.85,1.05)),
 dict(t=6.4,p=(-.72,7.52,1.58),at=(-1.55,6.25,.95),mm=38,focus=(-1.55,6.15,.96)),
 dict(t=7.4,p=(-1.27,7.08,1.48),at=(-1.55,6.0,.96),mm=40),
 dict(t=8.6,p=(-1.46,6.68,1.37),at=(-1.55,5.99,.96),mm=41),
 dict(t=9.97,p=(-1.53,6.38,1.29),at=(-1.55,5.98,.945),mm=41)],hand=.9,seed=17)
T.narr('老人只有50公斤。可是他们抱得很小心，好像怕把他弄醒。',F(.2),F(5.4))
T.finish(sc().camera)
