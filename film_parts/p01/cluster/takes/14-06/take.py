"""render script"""
import bpy,bmesh,os,sys,math,random
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','lib'))
import numpy as np
import s14 as Z, st139 as S, text3d as T, look, real14 as RL, dress14 as DR
from mathutils import Vector,Matrix,Euler,noise
V=Vector;O=bpy.data.objects;C=bpy.data.collections;SC=bpy.context.scene;N=510;R=random.Random(1406)
TEAR,SHOT1,SLOW,STOP,GO,POP=160,193,218,232,470,486
m=lambda f:f-22 if f<=254 else round(STOP+(f-254)*(GO-STOP)/286.,2) if f<=540 else f-70
c=S.begin(N,.75,28);S.state(place=14,hearse=False,toyota='碎窗',yukon=True,foil='whole')
RL.real_ground(detail=(2.3,7.9,4.8,10.9))
FX=bpy.data.collections.new('FX_1406');SC.collection.children.link(FX)

def rate(f):
    if f<SLOW:return 1.
    if f<STOP:u=(f-SLOW)/(STOP-SLOW);return .01+.99*(1-u)**2.2
    if f<GO:return .01
    return min(1.,.01+(f-GO+1)/3)
TAU=[0.]
for f in range(1,N+3):TAU.append(TAU[-1]+rate(f))
def tau(f):f=max(0,min(N+1,f));i=int(f);return TAU[i]+(TAU[min(i+1,N+2)]-TAU[i])*(f-i)
TK=[1,60,120,180,200,210]+list(range(SLOW,STOP+1,2))+[270,320,370,420,GO,GO+1,GO+2,GO+3,GO+5,GO+15,GO+30,N+1]

def ob(name,data,parent=None,loc=(0,0,0),rot=(0,0,0),sc=1.):
    o=O.new(name,data);FX.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler=rot;o.scale=(sc,)*3 if not hasattr(sc,'__len__') else sc;return o
def me(name,vs,fs,m=None,smooth=True):
    d=bpy.data.meshes.new(name);d.from_pydata([tuple(v) for v in vs],[],fs)
    if m:d.materials.append(m)
    if smooth:d.polygons.foreach_set('use_smooth',[True]*len(d.polygons))
    d.update();return d
def attr(d,vals):
    a=d.attributes.new('a','FLOAT','POINT');a.data.foreach_set('value',vals)
def key(o,path,pairs,const=False):
    for f,v in pairs:setattr(o,path,v);o.keyframe_insert(path,frame=f)
    for fc in S.curves(o):
        if fc.data_path==path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if const else 'LINEAR'
def vis(o,on=None,off=None):
    if on:o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=on)
    if off:
        if not on:o.hide_render=False;o.keyframe_insert('hide_render',frame=0)
        o.hide_render=True;o.keyframe_insert('hide_render',frame=off)
    for fc in S.curves(o):
        if fc.data_path=='hide_render':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
def fxmat(name,col,col2=None,strength=3.,edge=1.6,nscale=0.,nlo=.35,nhi=.65,stretch=(1,1,1)):
    """render script"""
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;l=t.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');mx=n.new('ShaderNodeMixShader');tr=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission')
    a=n.new('ShaderNodeAttribute');a.attribute_name='a';oi=n.new('ShaderNodeObjectInfo');sp=n.new('ShaderNodeSeparateColor');l.new(oi.outputs['Color'],sp.inputs[0])
    def mu(x,y,op='MULTIPLY'):
        q=n.new('ShaderNodeMath');q.operation=op
        for i,v in enumerate((x,y)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:l.new(v,q.inputs[i])
        return q.outputs[0]
    f=a.outputs['Fac']
    if edge:
        g=n.new('ShaderNodeNewGeometry');d=n.new('ShaderNodeVectorMath');d.operation='DOT_PRODUCT';l.new(g.outputs['Normal'],d.inputs[0]);l.new(g.outputs['Incoming'],d.inputs[1])
        f=mu(f,mu(mu(d.outputs['Value'],0.,'ABSOLUTE'),edge,'POWER'))
    if nscale:
        tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;l.new(tc.outputs['Object'],mp.inputs[0]);nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=nscale;nz.inputs['Detail'].default_value=3;l.new(mp.outputs[0],nz.inputs['Vector'])
        r=n.new('ShaderNodeMapRange');r.inputs[1].default_value=nlo;r.inputs[2].default_value=nhi;l.new(nz.outputs[0],r.inputs[0]);f=mu(f,r.outputs[0])
    f=mu(f,sp.outputs[0]);cl=n.new('ShaderNodeClamp');l.new(f,cl.inputs[0])
    if col2:
        mc=n.new('ShaderNodeMix');mc.data_type='RGBA';l.new(a.outputs['Fac'],mc.inputs[0]);mc.inputs[6].default_value=(*col2,1);mc.inputs[7].default_value=(*col,1);l.new(mc.outputs[2],em.inputs[0])
    else:em.inputs[0].default_value=(*col,1)
    em.inputs[1].default_value=strength;l.new(cl.outputs[0],mx.inputs[0]);l.new(tr.outputs[0],mx.inputs[1]);l.new(em.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],out.inputs[0]);return m
def airmat(name,ior,nscale,bump,stretch=(1,1,1),tint=(1,1,1)):
    """render script"""
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;l=t.links;n.clear()
    o=n.new('ShaderNodeOutputMaterial');mx=n.new('ShaderNodeMixShader');tr=n.new('ShaderNodeBsdfTransparent');rf=n.new('ShaderNodeBsdfRefraction');rf.inputs['Roughness'].default_value=.02;rf.inputs['IOR'].default_value=ior;rf.inputs['Color'].default_value=(*tint,1)
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=nscale;nz.inputs['Detail'].default_value=3;nz.inputs['Distortion'].default_value=1.2;bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.004
    l.new(tc.outputs['Object'],mp.inputs[0]);l.new(mp.outputs[0],nz.inputs['Vector']);l.new(nz.outputs[0],bp.inputs['Height']);l.new(bp.outputs[0],rf.inputs['Normal'])
    a=n.new('ShaderNodeAttribute');a.attribute_name='a';l.new(a.outputs['Fac'],mx.inputs[0]);l.new(tr.outputs[0],mx.inputs[1]);l.new(rf.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0]);return m
def tube(prof,seg=16):
    """render script"""
    vs=[];fs=[];A=[]
    for x,r,a in prof:
        for k in range(seg):t=2*math.pi*k/seg;vs.append((x,r*math.cos(t),r*math.sin(t)));A.append(a)
    for i in range(len(prof)-1):
        for k in range(seg):fs.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    return vs,fs,A
def noshadow(o):o.visible_shadow=False;o.visible_diffuse=False;return o
def aim(d):return V(d).to_track_quat('X','Z').to_euler()

for n in('2C_撕开','2C_整的'):S.hide(n,False)
def split(o,test,name):
    """render script"""
    o.data=o.data.copy();M=o.matrix_world.copy();S0={p.index for p in o.data.polygons if test(M@p.center)}
    new=O.new(name,o.data.copy());[k.objects.link(new) for k in o.users_collection];new.matrix_world=M
    for q,keep in((o,False),(new,True)):
        b=bmesh.new();b.from_mesh(q.data);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if (f.index in S0)!=keep],context='FACES');b.to_mesh(q.data);b.free()
    return new
bpy.context.view_layer.update()
sash=split(O['2C_窗3_推开'],lambda p:-8.708<p.x<-8.672 and 5.16<p.z<5.96 and 3.65<p.y<4.55,'2C_窗3_活扇');bpy.context.view_layer.update()
sl0=V(sash.location)
key(sash,'location',[(f,sl0-V((0,0,.62*(1-k)))) for f,k in((1,0),(TEAR+3,0),(TEAR+5,.13),(TEAR+6,.12),(TEAR+9,.62),(TEAR+12,.97),(TEAR+13,1.02),(TEAR+14,.985),(TEAR+16,1.),(N,1.))])
for o in C['2C_整的'].objects:Z.show(o,TEAR,False)
for o in C['2C_撕开'].objects:Z.show(o,TEAR,True)
def crease(P,seed,size):
    """render script"""
    rg=np.random.default_rng(seed);lo,hi=P.min(0),P.max(0);A_r=float((hi-lo).prod());h=np.zeros(len(P));wx=.004*np.sin(P[:,1]*31+seed)+.002*np.sin(P[:,0]*97);wy=.004*np.sin(P[:,0]*27+2*seed)+.002*np.sin(P[:,1]*88)
    Q=P+np.stack([wx,wy],1)
    for dens,L_,sl in((26,.30,.085),(150,.11,.105),(900,.042,.11),(3600,.018,.07)):
        for k in range(int(max(4,min(2600,dens*A_r/size)))):
            c_=rg.uniform(lo,hi);a=rg.uniform(0,np.pi);t=np.array([np.cos(a),np.sin(a)]);n_=np.array([-t[1],t[0]]);L=L_*np.exp(rg.normal(0,.45))*size**.5;d=Q-c_;m_=np.abs(d).max(1)<L*1.5;d=d[m_];u=d@t/L;v=d@n_/L
            w=np.clip(1-u*u,0,1)*np.clip(1-np.abs(v)*1.25,0,1);h[m_]+=rg.normal(0,sl)*L*w*.8
    return h
def crumple(name,w,h,step,seed,hole=None,amp=1.,torn=0.):
    nx,ny=int(w/step)+1,int(h/step)+1;X,Y=np.meshgrid(np.linspace(-w/2,w/2,nx),np.linspace(-h/2,h/2,ny));P=np.stack([X.ravel(),Y.ravel()],1);A_r=w*h
    z=amp*crease(P,seed,1. if A_r>1 else .35);z-=z.mean();ed=np.minimum(np.minimum(P[:,0]+w/2,w/2-P[:,0]),np.minimum(P[:,1]+h/2,h/2-P[:,1]));keep=np.ones(len(P),bool)
    if hole is not None:
        d=P-np.array(hole);rr=np.hypot(d[:,0],d[:,1]);an=np.arctan2(d[:,1],d[:,0]);R0=.0135+.0022*np.sin(3*an+1)+.0014*np.sin(7*an)+.0008*np.sin(13*an+2);z=z*np.clip(ed/.10,.15,1);keep=rr>R0;lip=np.exp(-np.clip(rr-R0,0,1)/.006);z=z*(1-.8*np.exp(-rr/.05))+lip*.006*(1+.5*np.sin(5*an))
        s_=np.where((rr>R0*.75)&(rr<R0+step))[0];P[s_]=np.array(hole)+d[s_]*(R0[s_]/rr[s_])[:,None];keep[s_]=True
    if torn:keep&=ed>torn*np.abs(np.sin(P[:,0]*61+seed)+np.sin(P[:,1]*83+seed*2)+np.sin((P[:,0]-P[:,1])*140))/3
    k=keep.reshape(ny,nx);q=(k[:-1,:-1]&k[1:,:-1]&k[:-1,1:]&k[1:,1:]);j,i=np.nonzero(q);a=j*nx+i;d=bpy.data.meshes.new(name);d.from_pydata(np.column_stack([P,z]).tolist(),[],np.column_stack([a,a+1,a+nx+1,a+nx]).tolist());d.materials.append(fm);d.polygons.foreach_set('use_smooth',[False]*len(d.polygons));d.update();return d
fm=S.mat('铝箔_皱',(.80,.81,.83),.17,1.);t_=fm.node_tree;b_=t_.nodes['Principled BSDF'];nz_=t_.nodes.new('ShaderNodeTexNoise');nz_.inputs['Scale'].default_value=38;nz_.inputs['Detail'].default_value=6;rm_=t_.nodes.new('ShaderNodeMapRange');rm_.inputs[3].default_value=.10;rm_.inputs[4].default_value=.36;tc_=t_.nodes.new('ShaderNodeTexCoord')
t_.links.new(tc_.outputs['Object'],nz_.inputs['Vector']);t_.links.new(nz_.outputs[0],rm_.inputs[0]);t_.links.new(rm_.outputs[0],b_.inputs['Roughness']);b_.inputs['Anisotropic'].default_value=.35
old=O['2C_铝箔_4'];mi=[i for i,x in enumerate(old.data.materials) if x.name=='铝箔'][0];old.data=old.data.copy();bm_=bmesh.new();bm_.from_mesh(old.data);bmesh.ops.delete(bm_,geom=[f for f in bm_.faces if f.material_index==mi],context='FACES');bm_.to_mesh(old.data);bm_.free()
for q in (O['2C_铝箔_1'],O['2C_撕剩的铝箔']):
    for sl_ in q.material_slots:
        if sl_.material and sl_.material.name=='铝箔':sl_.material=fm

FC=V((-8.885,4.10,5.32));foil=ob('铝箔_皱',crumple('铝箔_皱',1.26,1.90,.0034,3,hole=(4.10-3.979,5.281-5.32)),None,FC,(math.pi/2,0,-math.pi/2));vis(foil,None,TEAR)
r=random.Random(5)
jt=[(1,V((0,0,0))),(146,V((0,0,0)))]+[(f,V((r.uniform(-.004,.002)*(f-146)/4,r.uniform(-.002,.002)*(f-146)/6,0))) for f in range(148,TEAR+1,2)]
key(old,'location',jt);key(foil,'location',[(f,FC+v) for f,v in jt])
key(O['2C_撕剩的铝箔'],'location',[(f,(-.012*abs(math.sin(f*.9))*math.exp(-(f-TEAR)/16),.006*math.sin(f*1.7)*math.exp(-(f-TEAR)/16),0)) for f in range(TEAR,TEAR+60,2)])
O['2C_米白'].hide_render=True
for n in('灯_2C_0','灯_2C_1'):O[n].data=O[n].data.copy();O[n].data.energy=0.;O[n].hide_render=True
S.hide('育空_弹孔',False)
for n in('飘雪_近','飘雪_南','飘雪_北'):
    t=O[n].modifiers[0].node_group;st=next(x for x in t.nodes if x.type=='INPUT_SCENE_TIME');v=t.nodes.new('ShaderNodeValue');v.name='CLOCK'
    for s in list(st.outputs):
        for tgt in [l.to_socket for l in s.links]:t.links.new(v.outputs[0],tgt)
    for f in TK:v.outputs[0].default_value=tau(f)+37;v.outputs[0].keyframe_insert('default_value',frame=f)
    S.linear(t)
up=O.new('飘雪_高',O['飘雪_近'].data.copy());SC.collection.objects.link(up);up.location=(0,0,12)
m1=up.modifiers.new('g','NODES');m1.node_group=O['飘雪_近'].modifiers[0].node_group.copy()
x=m1.node_group.nodes['Map Range'];x.inputs[1].default_value,x.inputs[2].default_value=-2,-1
def amb(f):return 1. if tau(f)%26<13 else .02
last=None
for f in range(1,N+1):
    v=1. if STOP-6<=f<GO else amb(f)
    if v!=last:S.amber_level(v,f);last=v
for idb in [bpy.data.materials['丰田黄灯'].node_tree]+[o.data for o in C['丰田_黄灯'].objects if o.type=='LIGHT']:S.linear(idb,True)

HOLE=V((-8.89,3.979,5.281))
shaftm=fxmat('fx_shaft',(1,.62,.28),None,.22,edge=1.8,nscale=2.2,nlo=.2,nhi=.75)
shaftb=fxmat('fx_shaft_amber',(1,.36,.05),None,.30,edge=1.8,nscale=2.2,nlo=.2,nhi=.75)
motem=S.mat('fx_mote',(.9,.8,.65),.8,emit=(1,.7,.4),strength=.8);moteb=S.mat('fx_mote_amber',(.9,.8,.65),.8,emit=(1,.45,.1),strength=.9)
def shaft(name,dirn,L,m,mm,r1,blink,seed):
    dirn=V(dirn).normalized();rr=random.Random(seed);n=14
    vs,fs,A=tube([(L*(k/n)**1.6,.014+r1*(k/n)**1.6,.55*(1-(k/n))**.8*(1 if k else .8)) for k in range(n+1)],20);d=me(name,vs,fs,m);attr(d,A)
    s=noshadow(ob(name,d,None,HOLE+dirn*.006,aim(dirn)));vis(s,None,TEAR);G_=[]
    for q in range(6):
        mv=[];mf=[]
        for i in range(46):
            x=L*rr.random()**.8;w=(.012+r1*(x/L))*.92*math.sqrt(rr.random());a=rr.uniform(0,6.28);p=V((x,w*math.cos(a),w*math.sin(a)));e=rr.uniform(.0012,.0034);b=len(mv)
            mv+=[p+V(k)*e for k in((1,0,-.5),(-.5,.87,-.5),(-.5,-.87,-.5),(0,0,1))];mf+=[(b,b+1,b+2),(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3)]
        o=noshadow(ob(name+'_尘',me(name+'_尘',mv,mf,mm,False),s));ph=rr.uniform(0,9)
        key(o,'location',[(f,(.05*noise.noise((f*.006,ph,1)),.02*noise.noise((f*.007,ph,4)),.02*noise.noise((f*.006,ph,7))-.0001*f)) for f in range(1,TEAR+10,12)]);G_.append(o)
        if not blink:vis(o,None,TEAR)
        else:
            for f in range(1,TEAR+1):
                h=amb(f)<.5 or f==TEAR
                if f in(1,TEAR) or h!=(amb(f-1)<.5):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            S_=[fc for fc in S.curves(o) if fc.data_path=='hide_render']
            for k in S_[0].keyframe_points:k.interpolation='CONSTANT'
    sp=S.light(name+'_灯','SPOT',HOLE+dirn*.03,40 if blink else 60,(1,.36,.05) if blink else (1,.6,.27),.012,HOLE+dirn*3,.35,math.degrees(2*math.atan(r1/L))*1.05);E0=sp.data.energy
    if blink:key(s,'color',[(f,(amb(f),1,1,1)) for f in range(1,TEAR+1)],True);key(sp.data,'energy',[(f,E0*max(.03,amb(f))) for f in range(1,TEAR+1)],True)
    vis(sp,None,TEAR)
shaft('光柱_街灯',HOLE-V((-2.47,8.0,8.75)),3.9,shaftm,motem,.17,False,11)
shaft('光柱_丰田',HOLE-V((3.6,1.7,1.0)),3.0,shaftb,moteb,.12,True,12)
vis(S.light('针眼亮','POINT',HOLE+V((-.05,0,0)),.35,(1,.6,.3),.01),None,TEAR)
e=S.light('缝光','AREA',(-8.955,3.36,5.32),1.6,(1,.42,.09),.02,(-8.90,4.6,5.30));e.data.shape='RECTANGLE';e.data.size=.012;e.data.size_y=1.7
key(e.data,'energy',[(f,1.6*max(.16,amb(f))) for f in range(1,TEAR+1)],True);vis(e,None,TEAR)

r=random.Random(21)
for i in range(12):
    w=r.uniform(.10,.40);h=w*r.uniform(.5,.9)
    o=ob('箔片',crumple('箔片',w,h,w/70,40+i,amp=1.5,torn=.03),None);p=V((-8.94,r.uniform(3.6,4.6),r.uniform(4.6,6.0)));v=V((r.uniform(-.115,-.05),r.uniform(-.045,.045),r.uniform(-.01,.045)));e=[r.uniform(-3,3) for _ in range(3)];we=[r.uniform(-.32,.32) for _ in range(3)]
    vis(o,TEAR,TEAR+36);key(o,'location',[(TEAR+k,p+v*(k*(1-.012*k))+V((0,.02*math.sin(k*.5+i),-.0011*k*k))) for k in range(0,34,2)]);key(o,'rotation_euler',[(TEAR+k,[e[j]+we[j]*k for j in range(3)]) for k in range(0,34,3)])

fl=[];ice=S.mat('雪晶',(.86,.9,1),.25,emit=(.75,.82,1.),strength=.0,Transmission_Weight=.5)
for s in range(3):
    r=random.Random(60+s);vs=[];fs=[]
    def bar(p,q,w):
        p,q=V(p),V(q);t=(q-p).normalized();nn=V((-t.y,t.x,0))*w;zz=V((0,0,w*.8));b=len(vs);vs.extend([p+nn,p-nn,p+zz,p-zz,q+nn*.5,q-nn*.5,q+zz*.5,q-zz*.5]);fs.extend([(b,b+2,b+6,b+4),(b+2,b+1,b+5,b+6),(b+1,b+3,b+7,b+5),(b+3,b,b+4,b+7),(b+4,b+6,b+5,b+7)])
    br=[(r.uniform(.25,.4),.30),(r.uniform(.5,.62),.36),(r.uniform(.74,.82),.2)]
    for k in range(6):
        a=k*math.pi/3;u=V((math.cos(a),math.sin(a),0));bar((0,0,0),u,.055)
        for t,ln in br:
            for sg_ in(-1,1):w=V((math.cos(a+sg_*1.05),math.sin(a+sg_*1.05),0));bar(u*t,u*t+w*ln,.035)
    fl.append(me(f'雪晶{s}',vs,fs,ice,False))
def flake(p,sz,seed,on=205):
    r=random.Random(seed);e=V([r.uniform(0,6) for _ in range(3)]);o=ob('雪晶',fl[r.randrange(3)],None,p,e,sz);t0=tau(400);vel=V((r.uniform(.004,.016),r.uniform(-.004,.012),-r.uniform(.022,.040)));w=V([r.uniform(-.14,.14) for _ in range(3)]);kk=[f for f in TK if f>=on-6]
    key(o,'location',[(f,V(p)+vel*(tau(f)-t0)) for f in kk]);key(o,'rotation_euler',[(f,e+w*(tau(f)-t0)) for f in kk]);vis(o,on)

Z.torch(*Z.TORCH_REST);Z.orange_snow()
fk=dict(start=1)
Z.feet([(1.35,10.2),(1.3,8.4),(1.18,6.4),(1.28,4.4),(1.12,2.75)],frames=[-20]*40,size=.34,kind='boot',width=.14,seed=5,stride=.72,**fk)
Z.feet([(-1.75,10.2),(-1.72,8.2),(-1.25,7.0),(-.5,6.3)],frames=[-20]*40,size=.27,kind='sneaker',width=.10,seed=6,stride=.44,**fk)
Z.feet([(1.12,2.6),(1.3,3.2),(.95,3.9),(1.45,4.5)],frames=[-20]*40,size=.34,kind='boot',width=.17,seed=7,stride=.5,**fk)

MZ=V((-8.02,4.10,5.05))
A_,B_=V((.02,9.29,1.362)),V((-.55,9.52,1.376));C_,D_,E_=V((-.321,10.078,1.537)),V((.161,10.30,1.657)),V((-.671,10.392,1.697))
HY,HT=V((5.03,11.2,.575)),V((5.10,11.15,.80))
gr=lambda x,y:V((x,y,S.ground(x,y,1.4)))
G=[gr(*p) for p in ((2.75,8.45),(3.45,9.25),(4.05,9.85),(4.55,10.45),(5.62,11.75),(6.15,11.95),(4.0,11.35),(3.3,10.15))]
BL={}
def put(i,tgt,back=0,dist=None,size=2.):BL[i]=(tgt,dist or (tgt-MZ).length-back,size)
put(1,A_,.022,size=1.4);put(2,B_,.05,size=1.4);put(3,C_,.03,size=1.4);put(4,D_,dist=5.6,size=1.5);put(5,E_,dist=2.2,size=1.25)
put(6,G[0],.20,size=1.6);put(7,G[1],.20,size=1.6);put(8,G[2],.20,size=1.6);put(9,G[3],.20,size=1.6);put(10,HY,.03,size=1.6);put(11,HT,.03,size=1.6)
put(12,G[4],dist=(G[4]-MZ).length*.86,size=1.8);put(13,G[5],dist=9.3,size=1.7);put(14,G[6],dist=6.9,size=1.6);put(15,G[7],dist=3.7,size=1.4)
for i in range(16,31):
    u=(i-16)/14;el=math.radians(-3+62*u**.86);az=math.radians(27+5*u);hd=9.6-2.6*u;put(i,MZ+V((math.cos(az)*hd,math.sin(az)*hd,math.tan(el)*hd)),size=1.8+.5*u)
assert sorted(BL)==list(range(1,31))

ctl=[(-.0079,0),(-.0079,.0034),(-.0078,.0040),(-.0074,.0046),(-.0069,.00495),(-.0062,.00508),(-.002,.00508),(.0006,.00504),(.0020,.0049),(.0036,.0046),(.0050,.0041),(.0063,.0035),(.0072,.0029),(.0077,.0024),(.0079,.0018),(.00795,0)];sg=180;prof=[]
for (x0,r0),(x1,r1) in zip(ctl,ctl[1:]):
    n=max(1,int((x1-x0)/.0004));prof+=[(x0+(x1-x0)*k/n,r0+(r1-r0)*k/n) for k in range(n)]
prof.append(ctl[-1]);vs=[];fs=[]
for x,rr in prof:
    e_=max(0,min(1,(x+.0068)/.0005))*max(0,min(1,(.0014-x)/.0012))
    for k in range(sg):a=2*math.pi*k/sg;w=(k/sg*6+x*8)%1;gv=max(0,min(1,(w-.06)/.02))*max(0,min(1,(.42-w)/.02));q=1-.030*gv*e_;vs.append((x,rr*q*math.cos(a),rr*q*math.sin(a)))
for i in range(len(prof)-1):
    for k in range(sg):fs.append((i*sg+k,i*sg+(k+1)%sg,(i+1)*sg+(k+1)%sg,(i+1)*sg+k))
bm=S.mat('弹头_铜被甲',(.83,.47,.20),.2,1.);t_=RL.nn;nt=bm.node_tree;b=nt.nodes['Principled BSDF']
tc=t_(nt,'ShaderNodeTexCoord');sx=t_(nt,'ShaderNodeSeparateXYZ',{0:tc.outputs['Object']});oi=t_(nt,'ShaderNodeObjectInfo')
ang=RL.M(nt,'ARCTAN2',sx.outputs[2],sx.outputs[1]);tw=RL.M(nt,'ADD',ang,RL.M(nt,'MULTIPLY',sx.outputs[0],50.));cv=t_(nt,'ShaderNodeCombineXYZ',{0:RL.M(nt,'MULTIPLY',sx.outputs[0],90.),1:RL.M(nt,'COSINE',tw),2:RL.M(nt,'SINE',tw)})
sc_=t_(nt,'ShaderNodeTexNoise',{'Vector':cv.outputs[0],'Scale':42.,'Detail':5.,'Roughness':.7}).outputs[0];scr=RL.ramp(nt,sc_,.52,.66);sm_=t_(nt,'ShaderNodeTexNoise',{'Vector':tc.outputs['Object'],'Scale':420.,'Detail':6.,'Roughness':.62}).outputs[0]
soot=RL.M(nt,'MULTIPLY',RL.ramp(nt,sx.outputs[0],-.0045,-.0078),RL.ramp(nt,sm_,.35,.6,.35,1.));c1=RL.mix(nt,RL.ramp(nt,sm_,.40,.68),(.86,.50,.215,1),(.62,.30,.125,1));c2=RL.mix(nt,scr,c1,(.93,.66,.36,1));c3=RL.mix(nt,soot,c2,(.035,.028,.024,1));nt.links.new(c3,b.inputs['Base Color'])
nt.links.new(RL.M(nt,'ADD',RL.M(nt,'ADD',.13,RL.M(nt,'MULTIPLY',RL.ramp(nt,sm_,.35,.7),.22)),RL.M(nt,'MULTIPLY',soot,.4)),b.inputs['Roughness']);bp_=t_(nt,'ShaderNodeBump',{'Height':RL.M(nt,'ADD',sc_,RL.M(nt,'MULTIPLY',sm_,.35)),'Strength':.35,'Distance':.00012});nt.links.new(bp_.outputs[0],b.inputs['Normal'])
bul=me('弹头',vs,fs,bm)

q=18;vs,fs,A=tube([(-.0075-.30*(k/q)**1.35,(.0040+.0030*(k/q))*(1+.16*math.sin(k*1.9)*(k/q)),(1-k/q)**1.7*min(1,.35+k*.3)) for k in range(q+1)],14);wk=me('弹道',vs,fs,fxmat('fx_wake',(1,.60,.24),(.42,.44,.50),.30,edge=1.5,nscale=90,nlo=.25,nhi=.62,stretch=(.35,1,1)));attr(wk,A)
vs=[];fs=[];A=[];r=random.Random(3)
for k in range(6):
    x=-.022-.020*k-.0032*k*k;RR=.0062+.0024*k;tr=.00042+.0001*k;ty,tz=r.uniform(-.25,.25),r.uniform(-.25,.25);b0=len(vs);n1,n2=40,6
    for a in range(n1):
        t=2*math.pi*a/n1;rad=RR*(1+.05*math.sin(3*t+k)+.03*math.sin(5*t+2*k))
        for e in range(n2):s=2*math.pi*e/n2;rd=rad+tr*math.cos(s);yy,zz=rd*math.cos(t),rd*math.sin(t);vs.append((x+tr*math.sin(s)+ty*yy+tz*zz+.0010*math.sin(2*t+k),yy,zz));A.append(.85*(1-k/7.5)*(.55+.45*math.sin(t+k)))
    for a in range(n1):
        for e in range(n2):fs.append((b0+a*n2+e,b0+a*n2+(e+1)%n2,b0+((a+1)%n1)*n2+(e+1)%n2,b0+((a+1)%n1)*n2+e))
rings=me('涡纹',vs,fs,airmat('空气_涡',1.09,60,.1,tint=(.96,.98,1)));attr(rings,A)
q=40;vs,fs,A=tube([(-.0070-.42*(k/q)**1.3,(.0056+.0105*(k/q)**.8)*(1+.10*math.sin(k*1.4)),min(1,k/2)*(1-k/q)**.6) for k in range(q+1)],28);airm=me('扰动空气',vs,fs,airmat('空气_尾',1.045,120,.55,stretch=(.45,1,1)));attr(airm,A)

q=60;r=random.Random(8);vs,fs,A=tube([(k/q,1.,(.25+.75*(k/q)**1.5)*min(1,k/3)*(.35+.65*r.random())) for k in range(q+1)],8);seam=me('弹痕',vs,fs,fxmat('fx_seam',(.95,.70,.45),None,.16,edge=1.0,nscale=26,nlo=.42,nhi=.66,stretch=(3,0,0)));attr(seam,A)
BP={};BD={};hit=lambda i:SLOW+6+(i-1)*.33
for i in range(1,31):
    tgt,dst,sz=BL[i];dv=(tgt-MZ).normalized();p1=MZ+dv*dst;BP[i]=p1;BD[i]=dv;far=i>15;air=i in(4,5,12,13,14,15);arr=hit(i);st=arr-9;cr=.06 if far else .03 if air else .006
    root=ob(f'弹_{i:02d}',None,None,p1,aim(dv));root.empty_display_size=.02
    key(root,'location',[(st+k,MZ+dv*(dst*(1-(1-k/9)**2.6))) for k in range(10)]+[(STOP+40,p1+dv*cr*.16),(GO,p1+dv*cr),(GO+1,p1+dv*(cr+(9 if far else 2.4 if air else .02))),(GO+3,p1+dv*(cr+(60 if far else 6 if air else .03)))])
    b=ob(f'弹头_{i:02d}',bul,root,sc=sz);key(b,'rotation_euler',[(st,(i,0,0)),(arr,(i+14,0,0)),(GO,(i+18.2,0,0)),(GO+3,(i+60,0,0))])
    lw=.62 if far else 1.;w=noshadow(ob(f'弹道_{i:02d}',wk,root));w.color=(1. if far else .8,1,1,1);key(w,'scale',[(st,(sz*5,sz,sz)),(arr,(sz*2.2*lw,sz,sz)),(arr+4,(sz*lw,sz,sz)),(GO,(sz*lw*1.08,sz*1.12,sz*1.12)),(GO+2,(sz*8,sz,sz))])
    rg=noshadow(ob(f'涡纹_{i:02d}',rings,root,sc=sz));key(rg,'scale',[(arr-1,(sz*2,sz*.4,sz*.4)),(arr+5,(sz,)*3),(GO,(sz*1.10,sz*1.25,sz*1.25))]);key(rg,'rotation_euler',[(arr,(0,0,0)),(GO,(1.3,0,0))])
    ar=noshadow(ob(f'尾气_{i:02d}',airm,root));key(ar,'scale',[(st,(sz*3,sz*.5,sz*.5)),(arr+3,(sz,)*3),(GO,(sz*1.05,sz*1.2,sz*1.2))]);key(ar,'rotation_euler',[(arr,(0,0,0)),(GO,(.9,0,0))]);vis(ar,int(st)+1,GO+1)
    th=(.0010+.00012*dst);s=noshadow(ob(f'弹痕_{i:02d}',seam,None,MZ,aim(dv)));key(s,'scale',[(st,(.05,th,th)),(arr,(dst-.02,th,th)),(GO,(dst+cr-.02,th*1.5,th*1.5))]);key(s,'color',[(arr,(.9,1,1,1)),(STOP+30,(.42,1,1,1)),(GO,(.42,1,1,1)),(GO+4,(0,1,1,1))])
    for o,e in((b,3),(w,2),(rg,2),(s,5)):vis(o,int(st)+1,GO+e)

r=random.Random(55)
for i in range(1,31):
    n_=70 if i==5 else 26 if i in(4,15,30,29) else 10 if i>15 else 14;q=BD[i].to_track_quat('X','Z')
    for j in range(n_):
        x=-r.uniform(-.004,.34);a=r.uniform(0,6.28);w=(.013+.055*abs(x)**.8)*r.uniform(1.,1.7);p=BP[i]+q@V((x,w*math.cos(a),w*math.sin(a)));e=V([r.uniform(0,6) for _ in range(3)]);z=r.uniform(.0012,.0034);out_=(q@V((.3,math.cos(a),math.sin(a))))*.02
        o=ob('冲开的雪',fl[r.randrange(3)],None,p,e,z);key(o,'location',[(hit(i)-2,p-out_*.6),(hit(i)+2,p),(GO,p+out_),(GO+3,p+out_*9)]);key(o,'rotation_euler',[(hit(i),e),(GO,e+V([r.uniform(-1.6,1.6) for _ in range(3)]))]);vis(o,int(hit(i))-2,GO+3)

def burst(name,at,nrm,kind,n,size,ht,seed,m,spread=.9):
    """render script"""
    r=random.Random(seed);nrm=V(nrm).normalized();vs=[];fs=[];q=nrm.to_track_quat('Z','X')
    for _ in range(n):
        a=r.uniform(0,6.283);t=min(abs(r.gauss(0,spread*.62))+.08,1.45);dr=q@V((math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)));rad=size*(.12+r.random()**1.35*.95);p=dr*rad+V((0,0,-.12*rad*rad/size*r.random()));b=len(vs)
        if kind=='spark':
            ln=size*r.uniform(.05,.20);w=r.uniform(.0005,.0013);u=dr.orthogonal().normalized();v=dr.cross(u)
            vs+=[p+u*w,p-u*w*.5+v*w*.87,p-u*w*.5-v*w*.87,p-dr*ln,p+dr*w*3];fs+=[(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3),(b,b+1,b+4),(b+1,b+2,b+4),(b+2,b,b+4)]
        elif kind=='glass':
            e=r.uniform(.004,.016)*(1.4-rad/size*.7);E=Euler([r.uniform(0,6) for _ in range(3)]).to_matrix();an=[0,1.9+r.uniform(-.4,.4),4.1+r.uniform(-.4,.4)];ln=[r.uniform(.5,1.) for _ in an]
            vs+=[p+E@V((e*l_*math.cos(z),e*l_*math.sin(z),h)) for h in(-.0016,.0016) for z,l_ in zip(an,ln)];fs+=[(b,b+1,b+2),(b+3,b+5,b+4),(b,b+3,b+4,b+1),(b+1,b+4,b+5,b+2),(b+2,b+5,b+3,b)]
        else:
            e=r.uniform(.003,.012)*(1.25-.7*rad/size);vs+=[p+V(k)*e*r.uniform(.7,1.3) for k in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];fs+=[(b+x,b+y,b+z) for x in(0,1) for y in(2,3) for z in(4,5)]
    o=ob(name,me(name,vs,fs,m,False),None,at);vis(o,int(ht),GO+9);s=lambda k:(k,k,k);at=V(at)
    key(o,'scale',[(ht,s(.04)),(ht+2,s(.55)),(ht+5,s(.86)),(max(ht+9,STOP+3),s(1.)),(GO,s(1.09)),(GO+2,s(1.5)),(GO+9,s(2.6))]);key(o,'location',[(1,at),(GO+1,at),(GO+4,at+V((0,0,-.05))),(GO+9,at+V((0,0,-.55)))])
sm=S.mat('火星',(.3,.1,.03),.5,emit=(1,.40,.08),strength=14.);sm2=S.mat('火星白',(.3,.1,.03),.5,emit=(1,.70,.30),strength=30.);gm=S.mat('碎玻璃',(.85,.95,.95),.06,emit=(.55,.8,.85),strength=.12,Transmission_Weight=.75,IOR=1.45);cm=S.mat('漆屑',(.015,.015,.018),.25);pm=S.mat('玻璃粉',(.9,.95,1),.3,emit=(.8,.9,1),strength=.18)
def flashat(name,p,i,E,col):
    l=S.light(name,'POINT',p,0,col,.03);key(l.data,'energy',[(int(hit(i))-1,0),(hit(i),E),(STOP+4,E*.27),(GO,E*.2),(GO+3,0)])
for i,p in((1,A_),(2,B_)):
    dv=BD[i];n=V((-dv.x*.25,-dv.y*.25,1));burst(f'火星_{i}',p,n,'spark',95,.52,hit(i),30+i,sm,1.25);burst(f'火星白_{i}',p,n,'spark',34,.24,hit(i),40+i,sm2,1.0);burst(f'漆屑_{i}',p,n,'chip',60,.30,hit(i),50+i,cm,1.1);flashat(f'击点_{i}',p+V((0,-.03,.10)),i,34,(1,.5,.16))
gn=V((.02,-.80,.62));burst('碎玻璃_3',C_,gn,'glass',210,.58,hit(3),61,gm,1.1);burst('碎玻璃粉_3',C_,gn,'chip',150,.36,hit(3),62,pm,.9);burst('火星_3',C_,gn,'spark',26,.34,hit(3),63,sm,1.);flashat('击点_3',C_+gn*.16,3,30,(1,.62,.3))
for i,p in((10,HY),(11,HT)):burst(f'火星_{i}',p,(-.9,-.45,.35),'spark',90,.42,hit(i),70+i,sm,1.1);burst(f'火星白_{i}',p,(-.9,-.45,.35),'spark',30,.2,hit(i),75+i,sm2,1.)
flashat('击点_10',HY+V((-.10,-.06,.08)),10,26,(1,.5,.16))

ho=O['育空_弹孔件'];cen={1:A_,2:B_,3:C_,4:D_,5:E_};own={};cur=1;bpy.context.view_layer.update();Mw=ho.matrix_world.copy()
for p in ho.data.polygons:
    if ho.data.materials[p.material_index].name in('弹孔黑','玻璃碎白','弹孔铁皮'):w=Mw@p.center;cur=min(cen,key=lambda k:(cen[k]-w).length)
    own[p.index]=cur
for i in cen:
    q=O.new(f'弹孔_{i}',ho.data.copy());[k.objects.link(q) for k in ho.users_collection];q.parent=ho.parent;q.matrix_parent_inverse=ho.matrix_parent_inverse.copy();q.matrix_basis=ho.matrix_basis.copy()
    b=bmesh.new();b.from_mesh(q.data);b.faces.ensure_lookup_table();bmesh.ops.delete(b,geom=[f for f in b.faces if own[f.index]!=i],context='FACES');b.to_mesh(q.data);b.free();vis(q,int(hit(i))+1 if i<4 else GO+2)
ho.hide_render=True

snowm=bpy.data.materials['雪'];OCT=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
def column(seed):
    rg=np.random.default_rng(seed);na,nz=120,46;a=np.linspace(0,2*np.pi,na,endpoint=False);f=sum(rg.uniform(.4,1)*np.sin(k*a+rg.uniform(0,6)) for k in(2,3,5,8,13,21))/3.2;top=.58+.42*np.clip(f,-1,1);vs=[];fs=[]
    for j in range(nz):
        t=j/(nz-1);rad=.055+(.05+.16*t**1.6)*(1+.25*f*t);z=top*t
        n_=np.array([noise.noise((math.cos(x)*2.2*(1+j*.02)+seed,math.sin(x)*2.2*(1+j*.02),j*.09))*.045+noise.noise((math.cos(x)*9+seed,math.sin(x)*9,j*.35))*.018 for x in a])*(.3+t);vs+=list(zip(np.cos(a)*(rad+n_),np.sin(a)*(rad+n_),z+n_*.6))
    hole_=[noise.noise((math.cos(a[i%na])*5+seed,math.sin(a[i%na])*5,(i//na)*.16)) for i in range(na*nz)]
    for j in range(nz-1):
        for i in range(na):
            k=j*na+i
            if hole_[k]>.62-.95*(j/nz)**1.5:continue
            fs.append((k,j*na+(i+1)%na,(j+1)*na+(i+1)%na,(j+1)*na+i))
    n=5200;t=rg.random(n)**.75;an=rg.uniform(0,2*np.pi,n);w=(.07+.27*t)*(.55+.6*rg.random(n));p=np.stack([np.cos(an)*w,np.sin(an)*w,1.12*t*rg.uniform(.6,1.08,n)],1);e=.0009*np.exp(rg.normal(.35,.55,n))
    for c_,r_ in zip(p,e):
        b=len(vs);vs+=[tuple(c_+np.array(k)*r_*rg.uniform(.6,1.35)) for k in OCT];fs+=[(b+x,b+y,b+z) for x in(0,1) for y in(2,3) for z in(4,5)]
    return me(f'雪柱{seed}',vs,fs,snowm,True)
cols=[column(s) for s in range(4)]
for j,(i,p,h) in enumerate([(6,G[0],.50),(7,G[1],.66),(8,G[2],.58),(9,G[3],.74),(7.6,gr(3.75,9.52),.34),(8.5,gr(4.32,10.12),.42),(6.6,gr(3.12,8.84),.38),(9.6,gr(4.78,10.72),.40)]):
    dv=(p-MZ).normalized();o=ob(f'雪柱_{j}',cols[j%4],None,p-V((0,0,.01)),(dv.y*-.22,dv.x*.22,j*1.3));hh=hit(i);vis(o,int(hh),GO+16)
    key(o,'scale',[(hh,(h*.5,h*.5,.02)),(hh+3,(h*.8,h*.8,h*.62)),(max(hh+7,STOP+3),(h,h,h)),(GO,(h*1.05,h*1.05,h*1.07)),(GO+5,(h*1.4,h*1.4,h*1.1)),(GO+15,(h*2.,h*2.,.03))])

vs,fs,A=tube([(.02+.75*k/24,.035+.13*(k/24)**.7+.02*math.sin(k),math.sin(math.pi*min(1,k/24+.08))**.7) for k in range(25)],32);d=me('热气',vs,fs,airmat('空气_热',1.06,9,.7));attr(d,A);hv=noshadow(ob('热气',d,None,MZ,aim((.84,.42,.12))));vis(hv,SHOT1,GO+14)
key(hv,'rotation_euler',[(f,V(aim((.84,.42,.12+.004*(tau(f)-SHOT1))))+V((.37*tau(f),0,0))) for f in range(SHOT1,GO+14)]);key(hv,'scale',[(SHOT1,(.3,.5,.5)),(SHOT1+5,(1,1,1)),(STOP,(1.2,1.3,1.3)),(GO,(1.25,1.4,1.4)),(GO+14,(1.6,2,2))])
DR.breath(tuple(MZ),N,dir=(.84,.42,.25),start=SHOT1,speed=rate,level=lambda f:1. if SHOT1<=f<GO else 0.,size=.06,length=1.0,life=34,n=9,density=.8)
r=random.Random(77);sl=S.light('枪火_街','SPOT',MZ+V((-.1,0,.05)),0,(1,.60,.27),.10,(0,8.4,1.6),.8,150);pl=S.light('枪火_窗','POINT',MZ+V((.05,0,.08)),0,(1,.60,.27),.07)
r=random.Random(77);LV={f:r.choice((1.,.85,.62,1.,.30,.9,.10)) if f<SLOW else (.95 if int(tau(f)*1.1)%2==0 else .35) for f in range(SHOT1,STOP+1)}
LV[SHOT1]=1.;LV[STOP-2]=.9;LV[STOP-1]=.6;LV[STOP]=.8
es=[(1,0),(SHOT1-1,0)]+sorted(LV.items())+[(STOP+8,.16),(STOP+26,.04),(GO,.03),(GO+1,.7),(GO+2,0)]
key(sl.data,'energy',[(f,v*15000) for f,v in es]);key(pl.data,'energy',[(f,v*95) for f,v in es])

hy=O['消防栓.001'];bpy.context.view_layer.update();cap=split(hy,lambda p:p.z>.7,'消防栓_盖');sn=O['消防栓_雪'];TOP=V((5.186,11.2,.79));bpy.context.view_layer.update()
cap.data.transform(Matrix.Translation(-TOP)@cap.matrix_world);cap.matrix_world=Matrix.Translation(TOP)
ob('栓口',me('栓口',[(.082*math.cos(a*.2618),.082*math.sin(a*.2618),0) for a in range(24)],[tuple(range(24))],S.mat('栓口黑',(.01,.01,.012),.2)),None,(5.186,11.2,.690))
r=random.Random(31);key(cap,'location',[(1,TOP),(GO+8,TOP)]+[(f,TOP+V((r.uniform(-.004,.004),r.uniform(-.004,.004),r.uniform(0,.006)))) for f in range(GO+9,POP)]+[(POP+k,TOP+V((-.030*k,-.042*k,.215*k-.0042*k*k))) for k in range(27)])
key(cap,'rotation_euler',[(1,(0,0,0)),(POP,(0,0,0)),(POP+26,(.33*26,.21*26,.12*26))])
s0=V(sn.location);key(sn,'location',[(1,s0),(POP-1,s0)]+[(POP+k,s0+V((.03*k,.02*k,.10*k-.0055*k*k))) for k in range(0,20,2)]);key(sn,'rotation_euler',[(POP,(0,0,0)),(POP+20,(2.,1.,0))])
wm=S.mat('水',(.75,.86,.92),.04,emit=(.6,.75,.85),strength=.07,Transmission_Weight=.85,IOR=1.33)
b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=1.)
for v in b.verts:v.co*=1+.22*noise.noise(v.co*1.7)
blob=bpy.data.meshes.new('水团');b.to_mesh(blob);b.free();blob.materials.append(wm);blob.polygons.foreach_set('use_smooth',[True]*len(blob.polygons))
r=random.Random(90);OUT=V((5.186,11.2,.69))
for j in range(150):
    f0=POP+int(j*.165);v=V((-.32+r.gauss(0,.12+.001*j),-.24+r.gauss(0,.12),1.)).normalized()*((.09+.0011*min(j,90))*r.uniform(.75,1.2));e=r.uniform(.012,.040)*(1.4 if r.random()<.25 else 1);o=ob('水团',blob,None,OUT)
    key(o,'location',[(f0+k,OUT+v*k+V((0,0,-.0027*k*k))) for k in range(0,max(4,N+3-f0),2)]);key(o,'rotation_euler',[(f0,(r.random()*6,0,0)),(N+2,(r.random()*6,3,2))]);key(o,'scale',[(f0,(e,e,e*1.2)),(f0+5,(e*1.1,e*1.1,e*2.3)),(f0+14,(e*.8,e*.8,e*1.3))]);vis(o,f0)
q=16;vs,fs,A=tube([(k/q,(.066+.022*math.sin(k*1.3)*(k/q)+.03*(k/q))*(1-.75*(k/q)**6),1) for k in range(q+1)],16)
vs=[V((x,y+.05*x*math.sin(x*7)+.02*noise.noise((x*9,y*30,z*30)),z+.05*x*math.cos(x*6)+.02*noise.noise((x*8,y*30,5+z*30)))) for x,y,z in vs];rope=ob('水柱',me('水柱',vs,fs,wm),None,OUT-V((0,0,.05)));vis(rope,POP)
key(rope,'scale',[(POP,(.03,.5,.5)),(POP+3,(.22,.8,.8)),(POP+7,(.42,.9,.9)),(POP+10,(.38,1.1,1.1)),(POP+16,(.85,1.,1.)),(POP+27,(1.75,1.15,1.15))]);key(rope,'rotation_euler',[(POP+k,V(aim((-.32+.05*math.sin(k*.9),-.24+.05*math.cos(k*1.3),1)))) for k in range(0,28,2)])

P5,P15,P4=BP[5],BP[15],BP[4];s5=V((.35,-.93,.16)).normalized()
TO=V((1.35,1.55,.12));FT=V((1.15,4.6,.1));YK=V((-.05,8.9,.95));EY=V((-8.932,3.979,5.284))
eye=lambda t,k=0.:EY-(V(t)-HOLE).normalized()*k
def thru(t,k):q=HOLE+(HOLE-V(t)).normalized()*k;return q
lk=lambda *v:V(v).normalized()
P30=BP[30];D30=BD[30];sd=D30.cross(V((0,0,1))).normalized();u30=sd.cross(D30)
K=[dict(f=1,pos=(-10.75,2.62,4.93),look=(-8.89,3.93,5.24),lens=48),
   dict(f=30,pos=(-9.80,3.38,5.12),look=(-8.89,3.96,5.27),lens=55),
   dict(f=50,pos=(-9.16,3.86,5.37),look=(-8.80,3.978,5.24),lens=52),
   dict(f=62,pos=thru(TO,.085),look=TO,lens=50),
   dict(f=74,pos=thru(TO,.050),look=TO,lens=55),
   dict(f=94,pos=thru(TO+V((-.1,.7,0)),.046),look=TO+V((-.1,.7,0)),lens=62),
   dict(f=114,pos=thru(FT,.046),look=FT,lens=58),
   dict(f=134,pos=thru(YK,.046),look=YK,lens=56),
   dict(f=152,pos=thru(YK+V((-.1,.5,.3)),.050),look=YK+V((-.1,.5,.3)),lens=52),
   dict(f=161,pos=(-8.965,3.99,5.27),look=(-3.,6.6,2.9),lens=42),
   dict(f=169,pos=(-8.99,4.04,4.99),look=(-6,5.2,4.3),lens=32),
   dict(f=176,pos=(-8.70,4.09,4.86),look=(-5,5.6,4.2),lens=30),
   dict(f=182,pos=(-8.12,3.98,5.16),look=(-5.6,5.9,4.3),lens=30),
   dict(f=189,pos=(-7.42,3.35,5.58),look=(-6.9,5.6,4.9),lens=33),
   dict(f=197,pos=(-6.98,2.62,5.62),look=(-7.78,4.5,5.02),lens=38),
   dict(f=218,pos=(-6.86,2.42,5.55),look=(-7.72,4.5,5.02),lens=40),
   dict(f=232,pos=(-6.84,2.50,5.42),look=(-7.45,4.7,4.92),lens=42),
   dict(f=244,pos=P5-lk(.05,.98,.10)*.75+V((-.05,0,.10)),look=P5-BD[5]*.05,lens=62),
   dict(f=256,pos=P5-lk(.12,.97,.17)*.200,look=P5-BD[5]*.005,lens=82),
   dict(f=272,pos=P5-lk(.30,.94,.15)*.165,look=P5-BD[5]*.002,lens=88),
   dict(f=286,pos=P5-lk(.52,.84,.10)*.190,look=P5+BD[5]*.004,lens=85),
   dict(f=296,pos=BP[4]+V((-.55,-.62,.20)),look=BP[4]+BD[4]*1.0,lens=66),
   dict(f=307,pos=(-.05,8.28,1.90),look=(.0,9.35,1.40),lens=62),
   dict(f=318,pos=(.42,8.40,1.66),look=(.01,9.31,1.42),lens=74),
   dict(f=334,pos=(.70,8.52,1.62),look=(-.16,9.72,1.47),lens=72),
   dict(f=346,pos=(1.70,7.90,.95),look=(2.95,8.9,.42),lens=58),
   dict(f=357,pos=(2.10,7.62,.46),look=(3.05,8.85,.34),lens=56),
   dict(f=374,pos=(2.62,7.78,.42),look=(3.75,9.55,.40),lens=60),
   dict(f=386,pos=(2.1,7.6,1.6),look=(1.9,8.9,3.6),lens=48),
   dict(f=396,pos=BP[17]+V((.35,-.95,-.45)),look=BP[19],lens=45),
   dict(f=410,pos=BP[21]+V((.30,-.85,-.55)),look=BP[23],lens=46),
   dict(f=421,pos=BP[26]+V((.30,-.80,-.35)),look=BP[28],lens=48),
   dict(f=434,pos=BP[29]+V((.25,-.55,.15)),look=BP[29]+V((-2.6,.2,.45)),lens=50),
   dict(f=446,pos=P30+D30*.36+sd*.055+u30*.030,look=P30-D30*3.,lens=52),
   dict(f=469,pos=P30+D30*.52+sd*.050+u30*.026,look=P30-D30*6.,lens=50),
   dict(f=477,pos=(-.2,8.7,14.6),look=(-3.6,6.6,3.),lens=42),
   dict(f=487,pos=(3.9,11.0,6.6),look=(2.6,9.9,.6),lens=40),
   dict(f=496,pos=(6.45,12.75,1.75),look=(4.95,11.05,.62),lens=43),
   dict(f=503,pos=(6.75,13.05,.98),look=(5.10,11.15,1.02),lens=45),
   dict(f=510,pos=(6.80,13.10,.80),look=(5.05,11.1,1.45),lens=45)]
S.camera_path(c,K,hand=.55,seed=6)
r=random.Random(12);key(c,'delta_location',[(SHOT1-1,(0,0,0))]+[(f,[r.uniform(-1,1)*.011*LV[f] for _ in range(3)]) for f in sorted(LV)]+[(STOP+3,(0,0,0)),(POP-1,(0,0,0))]+[(POP+k,[r.uniform(-.025,.025)*(1-k/12) for _ in range(3)]) for k in range(13)])
def campos(f):
    x=[0,0,0]
    for fc in S.curves(c):
        if fc.data_path=='location':x[fc.array_index]=fc.evaluate(f)
    return V(x)
CP=[campos(f) for f in range(0,N+2)]
r=random.Random(44);n=0
while n<420:
    p=CP[int(r.uniform(236,440))]+V([r.gauss(0,.85) for _ in range(3)])
    if p.z<.35 or p.x<-7.3 or (-1.35<p.x<.95 and p.y>8.4 and p.z<2.0) or min((p-CP[k]).length for k in range(230,470,2))<.17 or min((p-q).length for q in BP.values())<.07:continue
    flake(p,r.uniform(.0014,.0036),n);n+=1
for j in range(90):
    p=V((-8.3+r.uniform(0,1.2),4.1+r.gauss(0,.25),4.86+r.gauss(0,.16)));v=V((-r.uniform(.05,.15),r.uniform(-.05,.05),r.uniform(-.02,.03)));f0=TEAR+4+r.randrange(18);o=ob('灌进来的雪',fl[j%3],None,p,(j,j*2,j*3),r.uniform(.002,.005))
    key(o,'location',[(f0+k,p+v*k+V((0,.02*math.sin(k*.6+j),-.0006*k*k))) for k in range(0,20,2)]);key(o,'rotation_euler',[(f0,(j,j*2,j*3)),(f0+19,(j+5,j*2+4,j*3))]);vis(o,f0,f0+19)

k1=S.light('顺光_弹','AREA',(0,0,0),0,(1,.60,.30),.5);k1.visible_camera=False;k1.data.shape='RECTANGLE';k1.data.size=.55;k1.data.size_y=.07
SUB=[(232,P5),(286,P5),(296,BP[4]),(307,BP[1]),(334,BP[1]),(350,BP[6]),(374,BP[7]),(396,BP[18]),(410,BP[22]),(424,BP[27]),(436,P30),(470,P30)]
def sub(f):
    for (a,p),(b,q) in zip(SUB,SUB[1:]):
        if a<=f<=b:return p.lerp(q,(f-a)/(b-a))
    return SUB[-1][1]
for f in range(232,472,2):
    t=sub(f);v=(t-CP[f]).normalized();p=t+v*.34+v.cross(V((0,0,1))).normalized()*-.22+V((0,0,.40));k1.location=p;k1.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler('XYZ',k1.rotation_euler);k1.keyframe_insert('location',frame=f);k1.keyframe_insert('rotation_euler',frame=f)
S.linear(k1);key(k1.data,'energy',[(231,0),(246,2.2),(290,2.2),(300,1.2),(340,1.),(378,1.),(396,2.4),(469,2.4),(471,0)])

for l_ in O:
    if l_.type=='LIGHT' and l_.name.startswith(('枪火','击点','针眼','缝光','光柱','顺光')):l_.visible_camera=False
look.wear(1.0,skip=('铝箔','弹头','火星','碎玻璃','玻璃粉','空气','fx_','水'))
look.haze(.0028,box=((-8.45,-16,.0),(8.4,34,17.5)));look.haze(.022,box=((-13.05,-1.6,3.7),(-8.895,5.25,6.3)))
for w_ in SC.world.node_tree.nodes:
    if w_.type=='BACKGROUND':w_.inputs['Strength'].default_value*=.2
look.lowkey(key=['灯_路灯0','灯_路灯3','灯_路灯4','灯_育空_近光','TORCH','枪火','顺光','击点','光柱','缝光','针眼','灯_丰田黄'],fill=.1)
SC.frame_set(1)
look.camera(c,focus=[(1,(-8.89,3.93,5.24)),(46,HOLE),(66,TO),(94,TO),(114,FT),(134,YK),(160,YK),(182,(-6,5.4,4.4)),(197,MZ),(236,MZ),(254,P5),(286,P5),(297,BP[4]),(307,A_),(322,A_),(334,C_),(350,BP[6]),(362,BP[6]),(374,BP[7]),(396,BP[18]),(410,BP[22]),(421,BP[27]),(440,P30),(456,P30),(469,P30-D30*.5),(486,HY),(510,HY)],depth=.26,frames=(1,N))
for fc in S.curves(c.data):
    if fc.data_path=='dof.aperture_fstop':
        for k in fc.keyframe_points:
            if 50<=k.co.x<=162 or 246<=k.co.x<=292 or 432<=k.co.x<=469:k.co.y=k.handle_left.y=k.handle_right.y=11.
T.narr('楼上看门的 Bebo 以为，他们是来抢货的。',50,152)
SC.frame_set(1)
T.finish(c)
