import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import sc08 as K,look
import bpy,math,random
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import drops as DP
from mathutils import Vector
from mathutils.bvhtree import BVHTree
N=480;FPS=30

ROSES_SLIDE=(0,-.09,0)
CASKET_SLIDE=(0,-.016,0)
SLIT=2.2
LOOSE=(('ROSE_MESH_05',-.20,1.44,.4),('ROSE_MESH_16',.05,1.47,2.2),('ROSE_MESH_11',.262,1.36,1.1))
K.setup(N);S=K.S;O=K.O;C=K.C;rnd=random.Random(803);rng=np.random.default_rng(803)
BEAT=0;DB=.45455;BAR=.4545;DBAR=1.81818;BR=14.9
beats=[BEAT+DB*i for i in range(18) if BEAT+DB*i<BR-.2]
bars=[BAR+DBAR*k for k in range(8)]
is_bar=lambda b:any(abs(b-x)<.05 for x in bars)
F=lambda t:1+t*FPS
def since(t):
    """render script"""
    p=[b for b in beats if b<=t+1e-6]
    return (t-p[-1],is_bar(p[-1])) if p else (9,False)
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
E0=O['HEARSE']
def _hide(*names,on=False):
    for n in names:
        if n in C:
            obs=list(C[n].all_objects);C[n].hide_render=not on
            for o in obs:K.vis(o,on)
K.hide_col=_hide
K.state(curtain='留缝',phone='锁屏',roses='FULL')
K.outside('canal',.9,frames=N,speed=2)
K.lamps(屏幕仪表=.10)
K.vis(O['屏漏光_中控'],False)
for o in O:
    if o.name.startswith('屏_'):K.vis(o,False)
m=O['中控屏'].data.materials[0];m.node_tree.nodes['发光'].inputs['Strength'].default_value=0
for l in list(m.node_tree.links):
    if l.to_node.name=='发光' and l.to_socket.name=='Strength':m.node_tree.links.remove(l)
K.hide_col('CASKET_INTERIOR','CASKET_MATTRESS','CASKET_FALSE_BOTTOM','CASKET_WATERDROPS')
for n in('LID_HEAD_TUFT','LID_FOOT_TUFT','LID_HEAD_BUTTONS','LID_FOOT_BUTTONS'):K.vis(O.get(n),False)
def link(o,parent=None):
    S.collection.objects.link(o);o.parent=parent;return o
def verts(o):
    a=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);M=np.array(o.matrix_world);return a@M[:3,:3].T+M[:3,3]
bpy.context.view_layer.update()

BV=[BVHTree.FromPolygons([tuple(v) for v in verts(O[n])],[tuple(p.vertices) for p in O[n].data.polygons]) for n in('LID_HEAD_SHELL','LID_FOOT_SHELL')]
def lid(x,y):
    r=[h for b in BV for h in[b.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))] if h[0]]
    return (max(r,key=lambda h:h[0].z)[:2]) if r else (None,None)
GX=np.linspace(-.335,.335,135);GY=np.linspace(1.006,2.07,214);GZ=np.array([[(lid(x,y)[0] or Vector((0,0,1.2))).z for x in GX] for y in GY])
def H(x,y):
    i=np.clip((x-GX[0])/(GX[1]-GX[0]),0,len(GX)-1.001);j=np.clip((y-GY[0])/(GY[1]-GY[0]),0,len(GY)-1.001);a=i.astype(int);b=j.astype(int);u=i-a;v=j-b
    return (GZ[b,a]*(1-u)+GZ[b,a+1]*u)*(1-v)+(GZ[b+1,a]*(1-u)+GZ[b+1,a+1]*u)*v

IW,IH=4100,6440;MK=np.zeros((IH,IW),'f');SC=np.zeros((IH,IW),'f');ng=np.random.default_rng(77)
def win(cx,cy,q):
    a=max(0,int((cx-q+.35)/.7*IW));b=min(IW,int((cx+q+.35)/.7*IW));c=max(0,int((cy-q-1)/1.1*IH));d=min(IH,int((cy+q-1)/1.1*IH));return a,b,c,d,*np.meshgrid(np.arange(a,b)/IW*.7-.35,np.arange(c,d)/IH*1.1+1)
def blob(cx,cy,a,b,th,k):
    i0,i1,j0,j1,X,Y_=win(cx,cy,max(a,b)*1.25);u=(X-cx)*math.cos(th)+(Y_-cy)*math.sin(th);v=-(X-cx)*math.sin(th)+(Y_-cy)*math.cos(th);e=(u/a)**2+(v/b)**2
    wb=.0011*np.sin(u*520+3*np.sin(v*310))+.0008*np.sin(v*610+2);m=np.clip((1.1-e+.25*np.sin(u*900)*np.sin(v*760))/.4,0,1)*k*(.45+.55*(np.sin((np.hypot(u,v*1.35+.3*a)+wb)*2*np.pi/.00055)>-.1));M_=MK[j0:j1,i0:i1];np.maximum(M_,m,out=M_)
def mark(cx,cy,rad_,k):
    i0,i1,j0,j1,X,Y_=win(cx,cy,rad_*1.6);t=np.arctan2(Y_-cy,X-cx);f=ng.uniform(0,6,4);q=np.hypot(X-cx,Y_-cy)/(rad_*(1+.16*np.sin(2*t+f[0])+.09*np.sin(3*t+f[1])+.05*np.sin(7*t+f[2])));m=k*(np.exp(-((q-1)/.05)**2)+.5*np.exp(-((q-.86)/.04)**2)+.16*(q<1));M_=MK[j0:j1,i0:i1];np.maximum(M_,m,out=M_)
def hand(cx,cy,th,k,sg=1):
    f=lambda x,y:(cx+x*math.cos(th)-y*math.sin(th),cy+x*math.sin(th)+y*math.cos(th))
    blob(*f(-.018*sg,-.012),.018,.030,th,k*.8);blob(*f(.020*sg,-.008),.017,.033,th,k*.6);blob(*f(0,.022),.036,.012,th,k)
    for x,y,l,a in((-.032,.058,.010,.16),(-.011,.071,.011,.04),(.011,.073,.011,-.05),(.031,.062,.010,-.15)):
        for h in(0,.026,.047):blob(*f((x-a*h*1.0)*sg,y+h-.012),.0072,l*.95,th+a*sg,k*(1 if h>.04 else .7))
    blob(*f(-.056*sg,.012),.0085,.016,th+.7*sg,k)
hand(-.13,1.20,.35,.75);hand(.15,1.30,-.5,.6,-1);hand(.02,1.44,.1,.35)
hand(.05,1.36,.8,.55)
for _ in range(60):mark(ng.uniform(-.3,.3),1.04+ng.random()*.6,.0015+.011*ng.random()**2.2,ng.uniform(.25,.8))
qr=random.Random(4)
for _ in range(170):
    x0,y0,a,l,w=qr.uniform(-.33,.33),qr.uniform(1.02,2.0),qr.gauss(math.pi/2,.5),qr.uniform(.02,.16),qr.uniform(.3,1);n=int(l/.00008);u=np.linspace(0,l,n);cv=qr.uniform(-1.5,1.5)
    i=((x0+np.cos(a+cv*u)*u+.35)/.7*(IW-1)).astype(int);j=((y0+np.sin(a+cv*u)*u-1.0)/1.1*(IH-1)).astype(int);ok=(i>=0)&(i<IW)&(j>=0)&(j<IH);SC[j[ok],i[ok]]=np.maximum(SC[j[ok],i[ok]],w)
im=bpy.data.images.new('盖面_手印划痕',IW,IH);im.colorspace_settings.name='Non-Color';px=np.zeros((IH,IW,4),'f');px[...,0]=MK;px[...,1]=SC;px[...,3]=1;np.clip(px,0,1,out=px);im.pixels.foreach_set(px.ravel());im.update()
nt=bpy.data.materials['S16_bronze_lid'].node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
tc=nt.nodes.new('ShaderNodeNewGeometry');mp0=nt.nodes.new('ShaderNodeMapping');mp0.inputs['Location'].default_value=(.5,-1.0/1.1,0);mp0.inputs['Scale'].default_value=(1/.7,1/1.1,1);ti=nt.nodes.new('ShaderNodeTexImage');ti.image=im;ti.extension='CLIP';sp=nt.nodes.new('ShaderNodeSeparateColor')
nt.links.new(tc.outputs['Position'],mp0.inputs[0]);nt.links.new(mp0.outputs[0],ti.inputs[0]);nt.links.new(ti.outputs[0],sp.inputs[0])
def ma(op,a_,b_):
    n=nt.nodes.new('ShaderNodeMath');n.operation=op
    for i_,v_ in enumerate((a_,b_)):
        if isinstance(v_,(int,float)):n.inputs[i_].default_value=v_
        else:nt.links.new(v_,n.inputs[i_])
    return n.outputs[0]
b.inputs['Coat Weight'].default_value=.8;b.inputs['Coat Roughness'].default_value=.035;b.inputs['Coat Tint'].default_value=(1,.86,.66,1)
nt.links.new(ma('ADD',.03,ma('ADD',ma('MULTIPLY',sp.outputs[0],.17),ma('MULTIPLY',sp.outputs[1],.14))),b.inputs['Coat Roughness'])
k=b.inputs['Roughness'];src=k.links[0].from_socket
nt.links.new(ma('ADD',ma('ADD',src,ma('MULTIPLY',sp.outputs[0],.20)),ma('MULTIPLY',sp.outputs[1],.35)),k)

CR=O['CASKET_ROOT'];off=np.array(CR.matrix_world.translation);pi=math.pi
def NORM(x,y):
    e=2e-3;x=np.clip(x,-.33,.33);y=np.clip(y,1.01,2.06);a=np.stack((-(H(x+e,y)-H(x-e,y))/(2*e),-(H(x,y+e)-H(x,y-e))/(2*e),np.ones_like(x)),1);return a/np.linalg.norm(a,axis=1)[:,None]
A,B,st=DP.simulate(H,NORM,beats,bars,BR,N);print('水珠',st);NP=A.shape[1]
A[:,:,:3]-=off
def fimg(n,a):
    im=bpy.data.images.new(n,NP,N,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED';im.pixels.foreach_set(a.astype('f').ravel());im.update();return im
IA,IB=fimg('水珠_位置',A),fimg('水珠_形状',B)
WM=bpy.data.materials['S16_water'].copy();WM.name='水珠_鼓点';bs=next(n for n in WM.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Transmission Weight'].default_value=1;bs.inputs['Roughness'].default_value=0;bs.inputs['IOR'].default_value=1.333
SC_=bpy.data.collections.new('水珠形状')
for n,v,f in DP.shapes():
    q=bpy.data.meshes.new(n);q.from_pydata(v.tolist(),[],f);q.polygons.foreach_set('use_smooth',[True]*len(q.polygons));q.materials.append(WM);q.validate();SC_.objects.link(bpy.data.objects.new(n,q))
me=bpy.data.meshes.new('鼓点水珠');me.from_pydata(A[0,:,:3].tolist(),[],[]);DR=link(bpy.data.objects.new('鼓点水珠',me),CR)
def drop_nodes():
    g=bpy.data.node_groups.new('水珠按帧摆','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');W=g.nodes.new;L=g.links.new
    gi,go=W('NodeGroupInput'),W('NodeGroupOutput');tm=W('GeometryNodeInputSceneTime');ix=W('GeometryNodeInputIndex')
    def M(op,a,b=None):
        n=W('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:L(v,n.inputs[i])
        return n.outputs[0]
    fr=M('MINIMUM',M('MAXIMUM',M('SUBTRACT',tm.outputs['Frame'],1),0),N-1);f0=M('FLOOR',fr);f1=M('MINIMUM',M('ADD',f0,1),N-1);w=M('SUBTRACT',fr,f0);fm=M('ROUND',fr);u=M('DIVIDE',M('ADD',ix.outputs[0],.5),NP)
    def smp(im,f):
        c=W('ShaderNodeCombineXYZ');L(u,c.inputs[0]);L(M('DIVIDE',M('ADD',f,.5),N),c.inputs[1]);t=W('GeometryNodeImageTexture');t.inputs['Image'].default_value=im;t.interpolation='Closest';t.extension='EXTEND';L(c.outputs[0],t.inputs['Vector']);return t.outputs['Color'],t.outputs['Alpha']
    def mix(a,b):
        n=W('ShaderNodeVectorMath');n.operation='SUBTRACT';L(b,n.inputs[0]);L(a,n.inputs[1]);m=W('ShaderNodeVectorMath');m.operation='SCALE';L(n.outputs[0],m.inputs[0]);L(w,m.inputs['Scale']);q=W('ShaderNodeVectorMath');q.operation='ADD';L(a,q.inputs[0]);L(m.outputs[0],q.inputs[1]);return q.outputs[0]
    (a0,_),(a1,_),(b0,s0),(b1,s1)=smp(IA,f0),smp(IA,f1),smp(IB,f0),smp(IB,f1);typ=smp(IA,fm)[1]
    pos=mix(a0,a1);ax=mix(b0,b1);sx=M('ADD',s0,M('MULTIPLY',M('SUBTRACT',s1,s0),w));ln=W('ShaderNodeVectorMath');ln.operation='LENGTH';L(ax,ln.inputs[0])
    sp=W('GeometryNodeSetPosition');L(gi.outputs[0],sp.inputs['Geometry']);L(pos,sp.inputs['Position'])
    sc=W('ShaderNodeCombineXYZ');L(sx,sc.inputs[0]);L(sx,sc.inputs[1]);L(ln.outputs['Value'],sc.inputs[2])
    e=W('ShaderNodeCombineXYZ');L(M('MULTIPLY',M('FRACT',typ),2*pi/.98),e.inputs[2]);er=W('FunctionNodeEulerToRotation');L(e.outputs[0],er.inputs[0]);al=W('FunctionNodeAlignRotationToVector');al.axis='Z';L(er.outputs[0],al.inputs['Rotation']);L(ax,al.inputs['Vector'])
    ci=W('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=SC_;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    io=W('GeometryNodeInstanceOnPoints');mp=W('GeometryNodeMeshToPoints');L(sp.outputs[0],mp.inputs['Mesh']);L(mp.outputs[0],io.inputs['Points']);L(ci.outputs[0],io.inputs['Instance']);io.inputs['Pick Instance'].default_value=True;L(M('FLOOR',M('ADD',typ,.0005)),io.inputs['Instance Index']);L(al.outputs[0],io.inputs['Rotation']);L(sc.outputs[0],io.inputs['Scale']);L(io.outputs[0],go.inputs[0]);return g
DR.modifiers.new('水珠','NODES').node_group=drop_nodes()
for mn in('S16_bronze_lid','S16_bronze'):
    nt=bpy.data.materials[mn].node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');k=b.inputs['Base Color'];x=nt.nodes.new('ShaderNodeHueSaturation');x.inputs['Value'].default_value=.46;nt.links.new(k.links[0].from_socket,x.inputs['Color']);nt.links.new(x.outputs[0],k)
def key(o,n,co):
    k=o.shape_key_add(name=n,from_mix=False);k.slider_min=-5;k.slider_max=5;k.data.foreach_set('co',np.asarray(co,'f').ravel());return k
def ki(k,v,f):k.value=v;k.keyframe_insert('value',frame=f)

fv=[];ff=[];q=np.random.default_rng(31)
for x0,y0,L_ in ((.205,1.13,.13),(.19,1.235,.10),(.225,1.31,.105),(.18,1.415,.15),(.235,1.50,.09),(-.20,1.12,.11),(-.215,1.25,.12),(-.19,1.36,.09),(-.23,1.47,.10)):
    sg_=1 if x0>0 else -1;ns_=70;a_=q.uniform(0,6,4);n0=len(fv)
    for i in range(ns_+1):
        e=i/ns_;px=x0+sg_*L_*e;py=y0-.018*e+.0055*math.sin(e*7+a_[0])*e+.0022*math.sin(e*19+a_[1]);w=(.0006+.0008*e+.0004*math.sin(e*23+a_[2])*e+.0026*math.exp(-((e-.965)/.03)**2))*min(1,e*12)*min(1,((1-e)*28)**.5);hgt=min(.0002+.00015*e+.0011*math.exp(-((e-.965)/.028)**2),w*.7)
        for c in range(9):
            v_=c/4-1;fv.append((px,py+v_*w,hgt*max(0,1-v_*v_)**.6))
    for i in range(ns_):
        for c in range(8):ff.append((n0+i*9+c,n0+i*9+c+1,n0+(i+1)*9+c+1,n0+(i+1)*9+c))
fv=np.array(fv);fv[:,2]+=H(np.clip(fv[:,0],-.336,.336),fv[:,1])+.00008;fm=bpy.data.meshes.new('水痕');fm.from_pydata((fv-off).tolist(),[],ff);fm.polygons.foreach_set('use_smooth',[True]*len(fm.polygons));fm.materials.append(WM);link(bpy.data.objects.new('水痕',fm),CR)

sg=next(n for n in bpy.data.materials['S16_slit_glow'].node_tree.nodes if n.type=='GROUP');SI=sg.inputs;SI['Position'].default_value=(.10,-.95,.0655);SI['Radius'].default_value=.85;SI['Color'].default_value=(.55,.77,1,1)
r=random.Random(5);lvl=.7
for f in range(1,N+1):
    t=(f-1)/30;u,b=since(t)
    if u<1/30 and t<BR:lvl=r.choice((.45,.7,.85,1.0)) if not b else 1.15
    SI['Strength'].default_value=SLIT*lvl*(.45+.55*math.exp(-u*5));SI['Strength'].keyframe_insert('default_value',frame=f)

FU=list(C['ROSES_FULL'].all_objects);TI=list(C['ROSES_TILTED'].all_objects)
TRIM=[o for o in FU if o.type=='MESH' and len(o.data.vertices) and not o.name.startswith('BASE') and min((o.matrix_world@Vector(b)).y for b in o.bound_box)<1.585]
for o in TRIM:o.hide_render=o.hide_viewport=True
FU=[o for o in FU if o not in set(TRIM)];print('收掉前沿',len(TRIM),'剩',len(FU))
C['ROSES_TILTED'].hide_render=False

for o in FU:
    if o.type=='MESH' and o.name.startswith(('ROSE_','SILVER','FERN')) and o.matrix_world.translation.y<1.80:
        r0=Vector(o.rotation_euler);j=random.Random(o.name)
        a=Vector([j.uniform(-1,1) for _ in range(3)])*math.radians(1.1 if o.data.name.startswith('ROSE') else 2.2);ph=j.random()*6
        o.rotation_mode='XYZ'
        for f in range(1,449):
            t=(f-1)/30;u,b=since(t);o.rotation_euler=r0+a*((1.2 if b else .7)*math.exp(-u*6)*math.sin(u*2*pi*7+ph));o.keyframe_insert('rotation_euler',frame=f)
        K.fix(o)
SW=451
for o,a,b in [(o,False,True) for o in FU if o.type=='MESH']+[(o,True,False) for o in TI if o.type=='MESH']:
    o.hide_viewport=False;o.hide_render=a;o.keyframe_insert('hide_render',frame=1);o.hide_render=b;o.keyframe_insert('hide_render',frame=SW);K.fix(o,'CONSTANT','hide_render')
for n in('ROSES_FULL_ROOT','ROSES_TILTED_ROOT'):
    o=O[n];o.hide_viewport=False;p=Vector(o.location);s=Vector(ROSES_SLIDE)
    K.kf(o,'location',[(447,p),(449,p+s*.12),(451,p+s*.5),(455,p+s*1.12),(458,p+s)],'BEZIER')

def m_nodes(ms):
    ms.use_nodes=True;nt_=ms.node_tree;nt_.nodes.clear();W_=nt_.nodes.new;L_=nt_.links.new
    def m_(op,a,b=None,c=None):
        n=W_('ShaderNodeMath');n.operation=op
        for i_,v_ in enumerate((a,b,c)):
            if v_ is None:continue
            if isinstance(v_,(int,float)):n.inputs[i_].default_value=v_
            else:L_(v_,n.inputs[i_])
        return n.outputs[0]
    return W_,L_,m_
PM=[];mp=bpy.data.materials.new('S16_petal_落');W_,L_,m_=m_nodes(mp)
at_=W_('ShaderNodeVertexColor');at_.layer_name='瓣';dif=W_('ShaderNodeBsdfPrincipled');dif.inputs['Roughness'].default_value=.46;dif.inputs['Specular IOR Level'].default_value=.32;trl=W_('ShaderNodeBsdfTranslucent');mx=W_('ShaderNodeMixShader');mx.inputs[0].default_value=.42;ou=W_('ShaderNodeOutputMaterial')
bp_=W_('ShaderNodeBump');bp_.inputs['Strength'].default_value=.35;bp_.inputs['Distance'].default_value=.0004;L_(at_.outputs['Alpha'],bp_.inputs['Height'])
for z_ in(dif.inputs['Base Color'],trl.inputs['Color']):L_(at_.outputs['Color'],z_)
for z_ in(dif,trl):L_(bp_.outputs[0],z_.inputs['Normal'])
L_(dif.outputs[0],mx.inputs[1]);L_(trl.outputs[0],mx.inputs[2]);L_(mx.outputs[0],ou.inputs[0])
WP=mp.copy();WP.name='S16_petal_湿';b_=next(n for n in WP.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b_.inputs['Roughness'].default_value=.12;b_.inputs['Coat Weight'].default_value=1;b_.inputs['Coat Roughness'].default_value=.03;next(n for n in WP.node_tree.nodes if n.type=='MIX_SHADER').inputs[0].default_value=.6
for k in range(6):
    n=60;g=[];col=[];r=random.Random(k+3);cu,cv,rl=r.uniform(.006,.011),r.uniform(.004,.009),r.uniform(.003,.008);asy=r.uniform(-.12,.12);p1,p2=r.uniform(0,6),r.uniform(0,6);wet=k==5
    for i in range(n):
        for j in range(n):
            u=i/(n-1);v=j/(n-1)*2-1;w=max(0,u**.62*(1-u**5.5))**.5*1.02+.10*(1-u);ww=w*(1+asy*v+.03*math.sin(u*11+p1)*abs(v)**3);e=max(abs(v)**6,u**14);notch=.05*math.exp(-(v/.16)**2)*u**6
            y_=(u-.5-notch+.015*math.sin(v*7+p2)*u**6)*.036;x_=v*ww*.0185
            z_=cu*(v*v)*w*.8+cv*(u-.38)**2*2.2+rl*e*(.6+.4*math.sin(v*5+p1))*.8+.0007*math.sin(v*9+u*6+p2)*u
            if wet:z_=z_*.05+.9*rl*ss(.55,1,v)*ss(.3,.9,u)+.00025*math.sin(v*17+u*9)
            g.append((x_,y_,z_))
            a_=v*3.2*(1-.45*u);ve=.5+.5*math.cos(a_*2*pi*1.9+.5*math.sin(u*14+v*3));ve=ve**6*(1-u*.35);ye=min(1,(1-u)**4*.9+e*.55*(.6+.4*math.sin(v*13+u*17+p1)));br_=max(0,e-.72)*1.5*max(0,math.sin(v*4+p2))
            c=[.86,.85,.79];c=[a*(1-ye)+b*ye for a,b in zip(c,(.76,.68,.42))];c=[a*(1-br_)+b*br_ for a,b in zip(c,(.33,.20,.08))];col+=[*(a*(1-.10*ve)*(.72 if wet else 1) for a in c),ve]
    mz=min(q_[2] for q_ in g);q=bpy.data.meshes.new('落瓣');q.from_pydata([(a,b,c-mz) for a,b,c in g],[],[(i*n+j,i*n+j+1,i*n+n+j+1,i*n+n+j) for i in range(n-1) for j in range(n-1)]);q.polygons.foreach_set('use_smooth',[True]*len(q.polygons));q.materials.append(WP if wet else mp);ca=q.color_attributes.new('瓣','FLOAT_COLOR','POINT');ca.data.foreach_set('color',col);PM.append(q)
fz=lambda x,y:float(H(np.array([x]),np.array([y]))[0])
def fling(o,p0,p1,t0,T,up,r1,spin):
    o.hide_render=True;o.keyframe_insert('hide_render',frame=1);o.hide_render=False;o.keyframe_insert('hide_render',frame=math.ceil(F(t0)))
    a=math.ceil(F(t0));b=max(a+2,round(F(t0+T)))
    for f in range(a,b+1):
        u=(f-a)/(b-a);p=Vector(p0).lerp(Vector(p1),u);p.z=p0[2]+(p1[2]-p0[2])*u*u+up*4*u*(1-u);o.location=p;o.rotation_euler=Vector(r1)+Vector(spin)*(1-u);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    K.fix(o);K.fix(o,'CONSTANT','hide_render')
for i in range(30):
    o=link(bpy.data.objects.new('落瓣',PM[i%6]),E0);s=rnd.uniform(.7,1.15);o.scale=(s,s,s);x=rnd.uniform(-.27,.27);y=rnd.choice((rnd.uniform(1.46,1.6),rnd.uniform(1.1,1.36)));x0=x*.6
    fling(o,(x0,rnd.uniform(1.6,1.75),rnd.uniform(1.42,1.52)),(x,y,fz(x,y)+.0004),15.02+rnd.random()*.08,rnd.uniform(.2,.55),rnd.uniform(.01,.09),(rnd.uniform(-.06,.06),math.atan(max(-1,min(1,(fz(x-.01,y)-fz(x+.01,y))/.02))),rnd.uniform(0,6)),[rnd.uniform(-7,7) for _ in range(3)])
for d,x,y,rz in LOOSE:
    d=bpy.data.meshes.get(d) or next(o.data for o in TI if o.type=='MESH' and o.name.startswith('ROSE_'))
    o=link(bpy.data.objects.new('落花',d),E0);v=np.empty(len(d.vertices)*3,'f');d.vertices.foreach_get('co',v);v=v.reshape(-1,3)@np.array(K.Euler((-1.15,.25,rz)).to_matrix() if hasattr(K,'Euler') else __import__('mathutils').Euler((-1.15,.25,rz)).to_matrix()).T
    z=float((H(np.clip(x+v[:,0],-.33,.33),y+v[:,1])-v[:,2]).max())-.004;fling(o,(x*.7,1.66,1.46),(x,y,z),15.02,.3,.03,(-1.15,.25,rz),(-3.5,1,2))
def wrapped(k,x,y,a,n_):
    q=PM[k].copy();c_=np.empty(len(q.vertices)*3);q.vertices.foreach_get('co',c_);c_=c_.reshape(-1,3);X=x+c_[:,0]*math.cos(a)-c_[:,1]*math.sin(a);Y_=y+c_[:,0]*math.sin(a)+c_[:,1]*math.cos(a);w_=1 if k==5 else .7
    h0=fz(x,y);hh=H(X,Y_);c_=np.stack((X,Y_,np.maximum(hh+.00015,h0+(hh-h0)*w_+c_[:,2]+.0002)),1)-off;q.vertices.foreach_set('co',c_.ravel());return link(bpy.data.objects.new(n_,q),CR)
for x,y,a,k in((.105,1.405,2.2,1),(-.125,1.255,.7,3),(.065,1.262,4.0,5)):
    o=wrapped(k,x,y,a,'早落的瓣');K.kf(o,'location',[(448,(0,0,0)),(454,(0,-.05,0)),(463,(0,-.11,-.003))])

def yr(o):
    b=[(o.matrix_world@Vector(v)).y for v in o.bound_box];return min(b),max(b)
hid=0
for cn in('HERO_cabin','HERO_cupphone','圣卡','玻璃雾气','外后视镜镜面','iPhone'):
    if cn not in C:continue
    for o in list(C[cn].all_objects):
        if o.type not in('MESH','CURVE','FONT') or o.hide_render:continue
        a,b=yr(o)
        if '头枕' in o.name:o.hide_render=True;hid+=1;continue
        if b<.52 and a>-6:
            hid+=1
            for f,v in((1,b<-.30),(112,True),(458,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
            K.fix(o,'CONSTANT','hide_render')
print('藏掉前舱零件',hid)

p=Vector(CR.location);s=Vector(CASKET_SLIDE);K.kf(CR,'location',[(447,p),(450,p+s*1.15),(453,p+s*.9),(456,p+s)])
for i in range(19):
    o=O.get(f'滚轮_{i:02d}')
    if not o:continue
    o.rotation_mode='XYZ';e=Vector(o.rotation_euler);a=0;pts=[(1,e.copy())]
    for t,d in((2.4,.05),(4.9,-.04),(7.6,.06),(10.2,-.05),(12.9,.05),(14.9,.66)):
        pts.append((F(t),e+Vector((a,0,0))));a+=d;pts.append((F(t)+(5 if d<.5 else 4),e+Vector((a,0,0))))
    K.kf(o,'rotation_euler',pts)
for n,sg in(('帘_留缝_右',-1),('帘_留缝_左',1)):
    o=O[n];a=verts(o);o.shape_key_add(name='Basis',from_mix=False);ht=np.clip((1.70-a[:,2])/1.08,0,1);edge=np.clip(1-(abs(a[:,0])-.09)/.35,0,1)
    d=np.zeros_like(a);d[:,1]=-ht**.8*.30;d[:,0]=0;k1=key(o,'前甩',a+d)
    d=np.zeros_like(a);d[:,0]=-sg*edge*np.clip(ht*4,0,1)*.19;k2=key(o,'合上',a+d)
    d=np.zeros_like(a);w=np.clip(ht*1.4,0,1);d[:,1]=np.sin(a[:,0]*26+a[:,2]*5)*w*.012;d[:,0]=sg*edge*w*.012;k3=key(o,'拂',a+d)
    for f in range(1,N+1):
        t=(f-1)/30;u,b=since(t)
        ki(k3,.6*math.sin(t*1.7+sg)+(.5 if b else .25)*math.exp(-u*5)*math.sin(u*30)+1.6*math.exp(-((t-2.7)/.35)**2),f)
        ki(k1,.03*math.sin(t*1.3)+(ss(14.9,15.22,t)*1.0-.35*ss(15.3,15.65,t)),f);ki(k2,ss(15.5,15.85,t)*.8,f)
    K.fix(o.data.shape_keys)
    e=O.get(n+'_环')

RED=(1,.04,.05);GRN=(.05,1,.32);AMB=(1,.60,.26);COLDW=(.74,.86,1);curve=lambda P,t:K.spline(P,t)
def lamp(n,at,look,e,col,w,h,pts=None,**k):
    l=K.light(n,'AREA',at,e,col,w,look=look,parent=E0,shape='RECTANGLE',size_y=h);l.visible_camera=False
    for a_,v_ in k.items():setattr(l,a_,v_)
    if pts:
        for f in range(1,N+1,3):l.data.energy=max(0,e*curve(pts,(f-1)/30));l.data.keyframe_insert('energy',frame=f)
        K.fix(l.data)
    return l
q=random.Random(6);fl_=[(0,1.0)]
while fl_[-1][0]<16:fl_.append((fl_[-1][0]+q.uniform(.5,.95),q.uniform(.55,1.35)))
key_=lamp('主光_帘缝',(.02,.50,1.60),(0,1.30,1.33),.75,AMB,.035,.40,[(t,v*ss(2.6,5.2,t)+.12) for t,v in fl_]);key_.data.spread=math.radians(110)
RC=bpy.data.collections.new('主光不照花')
for o in FU+TI:
    if o.type=='MESH':RC.objects.link(o)
key_.light_linking.receiver_collection=RC
for c in RC.collection_objects:c.light_linking.link_state='EXCLUDE'
for f in range(1,N+1,4):
    t=(f-1)/30;key_.location.x=.075*math.sin(t*1.15+.4);key_.keyframe_insert('location',frame=f)
tail=lamp('后窗冷光',(.45,2.95,1.69),(-.03,1.33,1.35),.16,COLDW,.16,.07,[(0,1),(5.5,1),(8.0,.30),(9.2,.08),(16,.08)]);tail.data.spread=math.radians(40)
TP=[(0,1),(5.5,1),(8.0,.30),(9.2,.08),(16,.08)];tail2=lamp('后窗冷光_花边',(.45,2.95,1.69),(-.03,1.45,1.45),1.1,COLDW,.16,.07,TP,visible_glossy=False);tail2.data.spread=math.radians(40)
fold=lamp('帘褶',(-.50,.10,1.42),(-.14,.60,1.15),.9,AMB,.08,.5,[(0,1),(2.6,1),(3.6,.25),(16,.25)])
back=lamp('帘背',(.0,.70,1.74),(.0,.62,1.2),.10,AMB,.5,.02,[(0,0),(3.5,0),(5,1),(16,1)])
def mirror_only(n,sx_,sy_,ms):
    me_=bpy.data.meshes.new(n);me_.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]);uv=me_.uv_layers.new(name='UV');uv.data.foreach_set('uv',(0,0,1,0,1,1,0,1));o=link(bpy.data.objects.new(n,me_),E0);o.scale=(sx_,sy_,1);me_.materials.append(ms)
    o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False;return o
def sweep_mat(n,seed,col,peak):
    ms=bpy.data.materials.new('LOOK_'+n);W_,L_,m_=m_nodes(ms);u_=W_('ShaderNodeUVMap');x_=W_('ShaderNodeSeparateXYZ');L_(u_.outputs[0],x_.inputs[0]);U,V=x_.outputs[0],x_.outputs[1]
    def nz_(sc,o_,det=3):
        q_=W_('ShaderNodeTexNoise');q_.noise_dimensions='1D';q_.inputs['Scale'].default_value=sc;q_.inputs['Detail'].default_value=det;L_(m_('ADD',V,o_+seed*7.3),q_.inputs['W']);return q_.outputs[0]
    wd=m_('ADD',.05,m_('MULTIPLY',m_('POWER',nz_(4,3.1),2),.55));ct=m_('ADD',.5,m_('MULTIPLY',m_('SUBTRACT',nz_(2.5,9.7),.5),.4));g_=m_('DIVIDE',m_('SUBTRACT',U,ct),wd);g_=m_('EXPONENT',m_('MULTIPLY',m_('MULTIPLY',g_,g_),-1))
    ed=m_('MULTIPLY',m_('MULTIPLY',V,m_('SUBTRACT',1,V)),4);sg=W_('ShaderNodeMapRange');sg.interpolation_type='SMOOTHSTEP';L_(nz_(6,1.3,2),sg.inputs[0]);sg.inputs[1].default_value=.38;sg.inputs[2].default_value=.62
    em=W_('ShaderNodeEmission');em.inputs[0].default_value=(*col,1);L_(m_('MULTIPLY',m_('MULTIPLY',g_,m_('POWER',ed,1.5)),m_('MULTIPLY',m_('ADD',sg.outputs[0],.08),peak)),em.inputs[1]);ou=W_('ShaderNodeOutputMaterial');L_(em.outputs[0],ou.inputs[0]);return ms
for i,(t0,T_,x,c,pk) in enumerate(((-.4,1.9,-.38,(.50,.72,1),1.0),(2.0,1.8,-.30,(1,.66,.34),.8),(4.15,1.9,-.36,(.50,.72,1),1.2),(6.5,1.7,-.42,(1,.66,.34),.9),(8.3,2.0,-.10,(.50,.72,1),1.0),(10.7,1.8,.30,(.50,.72,1),1.1),(12.6,2.0,-.30,(1,.66,.34),.9),(14.5,1.0,.10,(.50,.72,1),1.3))):
    o=mirror_only(f'路灯扫{i}',.11,1.15,sweep_mat(f'路灯扫{i}',i,c,pk));d=(Vector((x*.25,0,1.34))-Vector((x,0,1.765))).normalized();z=-d;yv=Vector((0,1,0));o.rotation_euler=K.Matrix((yv.cross(z),yv,z)).transposed().to_euler();K.kf(o,'location',[(F(t0),(x,.1,1.765)),(F(t0+T_),(x,3.6,1.765))])
ms=bpy.data.materials.new('LOOK_顶棚微光');W_,L_,m_=m_nodes(ms);em=W_('ShaderNodeEmission');em.inputs[0].default_value=(1,.80,.60,1);u_=W_('ShaderNodeUVMap');x_=W_('ShaderNodeSeparateXYZ');L_(u_.outputs[0],x_.inputs[0]);L_(m_('MULTIPLY',m_('POWER',m_('MULTIPLY',m_('MULTIPLY',x_.outputs[0],m_('SUBTRACT',1,x_.outputs[0])),4),1.2),m_('MULTIPLY',m_('MULTIPLY',x_.outputs[1],m_('SUBTRACT',1,x_.outputs[1])),.13)),em.inputs[1]);ou=W_('ShaderNodeOutputMaterial');L_(em.outputs[0],ou.inputs[0])
SHN=mirror_only('顶棚微光',1.15,2.9,ms);SHN.location=(0,2.1,1.775);SHN.visible_transmission=True
ms=ms.copy();ms.name='LOOK_顶棚透光';next(n for n in ms.node_tree.nodes if n.type=='EMISSION').inputs[0].default_value=(1,.66,.32,1);q_=next(n for n in ms.node_tree.nodes if n.type=='MATH' and abs(n.inputs[1].default_value-.13)<1e-4 and not n.inputs[1].is_linked);q_.inputs[1].default_value=5
THR=mirror_only('顶棚透光',.42,.42,ms);THR.location=(0,1.40,1.77);THR.visible_glossy=False;THR.visible_transmission=True

GLOW=[lamp(f'水珠透光{k}',(0,1.6,1.45),(0,1.3,1.35),e,c,.20,.30,visible_glossy=False,visible_diffuse=False,visible_volume_scatter=False) for k,(e,c) in enumerate(((1.15,(1,.66,.30)),(.80,(1,.74,.44))))]

for i,(c,x) in enumerate(((RED,.5),(AMB,-.5),(GRN,.5),((.9,.95,1),-.45))):
    l=K.light(f'甩光{i}','AREA',(x,1.2,1.68),1,c,.08,look=(-x*.3,1.4,1.33),parent=E0);l.visible_camera=False
    K.kf(l.data,'energy',[(446,0)]+[(447+k,(1.6 if c!=AMB else 1.2)*max(0,random.Random(i*31+k).uniform(-.8,1))) for k in range(0,20,2)]+[(470,0)]);K.kf(l,'location',[(446,(x,.7,1.68)),(476,(x,2.6,1.68))])

q=np.random.default_rng(12)
for k in range(3):
    v=[];f=[];o_=0
    for _ in range(170):
        c=np.array((q.uniform(-.5,.5),q.uniform(.7,2.1),q.uniform(1.36,1.74)));a_=q.uniform(.00010,.00026);fib=q.random()<.18;e=q.normal(size=3);e/=np.linalg.norm(e);w=np.cross(e,(.3,.5,.8));w/=np.linalg.norm(w);u=np.cross(e,w)
        if fib:
            L_=q.uniform(.0012,.004);pts=[c+e*L_*(i/4-.5)+w*L_*.35*math.sin(i/4*pi) for i in range(5)]
            for i,p_ in enumerate(pts):v+=[p_+w*.00003,p_-w*.00003,p_+u*.00005]
            for i in range(4):
                for j in range(3):f.append((o_+i*3+j,o_+i*3+(j+1)%3,o_+i*3+3+(j+1)%3,o_+i*3+3+j))
            o_+=15
        else:
            v+=[c+e*a_,c-e*a_*.8,c+w*a_,c-w*a_*.7,c+u*a_,c-u*a_*.9];f+=[tuple(o_+z for z in t_) for t_ in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))];o_+=6
    m=bpy.data.meshes.new('浮灰');m.from_pydata([tuple(x) for x in v],[],f);mt=bpy.data.materials.get('浮灰') or bpy.data.materials.new('浮灰');mt.use_nodes=True;bs_=next(n for n in mt.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs_.inputs['Base Color'].default_value=(.8,.78,.74,1);bs_.inputs['Roughness'].default_value=.9;m.materials.append(mt)
    d=link(bpy.data.objects.new('浮灰',m),E0)
    for f_ in list(range(1,449,16))+[448]:
        t=(f_-1)/30;d.location=(.03*math.sin(t*.31+k*2),.05*math.sin(t*.23+k),.018*math.sin(t*.47+k*1.3)-.0015*t);d.keyframe_insert('location',frame=f_)
    y0=d.location.copy();K.fix(d,'BEZIER')
    for i,dy in((456,-.05),(464,-.17),(480,-.42)):d.location=y0+Vector((0,dy,0));d.keyframe_insert('location',frame=i)

def orb(az,el,d,c=(0,1.30,1.352)):
    a,e=math.radians(az),math.radians(el);return(c[0]+d*math.cos(e)*math.sin(a),c[1]-d*math.cos(e)*math.cos(a),c[2]+d*math.sin(e))
pos=[(0,(0,-.25,1.21)),(1.1,(.0,.02,1.23)),(2.0,(0,.36,1.30)),(2.7,(0,.60,1.41)),(3.4,orb(4,25,.56)),(4.2,(.27,.755,1.655)),(5.1,(.35,.825,1.68)),(6.1,(.42,.97,1.66)),(7.1,orb(79,28,.50)),(8.1,orb(101,28,.49)),(9.0,orb(122,28,.47)),(9.8,orb(139,27,.44)),
     (10.6,(.40,1.60,1.44)),(11.35,(.465,1.60,1.215)),(12.0,(.463,1.565,1.205)),(12.8,(.36,1.55,1.43)),(13.7,(.17,1.545,1.56)),(14.9,(.13,1.53,1.575)),(15.05,(.12,1.47,1.58)),(15.25,(.09,1.32,1.55)),(15.5,(.04,1.03,1.47)),(15.75,(.01,.77,1.39)),(16,(.0,.50,1.31))]
look_=[(0,(0,1.0,1.045)),(1.1,(0,1.0,1.06)),(2.0,(0,1.08,1.12)),(2.7,(0,1.2,1.27)),(3.4,(0,1.28,1.345)),(4.2,(.05,1.38,1.365)),(5.1,(.09,1.40,1.365)),(6.1,(.06,1.37,1.355)),(8.1,(.0,1.30,1.343)),(9.0,(.01,1.275,1.34)),(9.8,(.03,1.25,1.335)),
     (10.6,(.24,1.18,1.20)),(11.35,(.355,1.09,.90)),(12.0,(.35,1.06,.915)),(12.8,(.17,1.12,1.25)),(13.7,(.02,1.14,1.345)),(14.9,(.01,1.13,1.335)),(15.05,(.01,1.10,1.28)),(15.25,(.0,1.0,1.30)),(15.5,(.0,.62,1.30)),(15.75,(-.02,.20,1.24)),(16,(-.10,-.25,1.17))]
foc=[(0,1.0),(1.1,1.05),(2.0,.8),(2.7,.68),(3.4,.55),(4.2,.68),(5.1,.68),(6.1,.62),(7.1,.50),(8.1,.485),(9.0,.465),(9.8,.40),(10.5,.40),(11.35,.60),(12.0,.58),(12.8,.46),(13.7,.46),(14.9,.46),(15.25,.45),(15.5,.6),(16,.7)]
rol=[(0,0),(2.5,1),(4,0),(6,2),(8,0),(9.6,-1),(11.3,-3),(12.8,0),(14.85,0),(15.05,-3),(15.35,2.5),(15.7,-2),(16,-4.5)]
fs=[(0,2.8),(2.5,5),(3.6,12),(5,14),(9.6,13),(11.3,11),(12.8,14),(15,14),(16,7)]
cam=K.camera(N,pos,look_,[(0,40),(2.4,35),(3.6,32),(5.2,30),(7.0,40),(9.6,48),(11.35,36),(13.2,36),(15,36),(16,28)],foc,fs,parent=E0,shake=.0010,rot=.12,seed=83,roll=rol,near=.008)
cam.rotation_mode='QUATERNION'
for f in range(446,N+1):
    u=max(0,(f-448)/30);e=.018*ss(0,.10,u)*math.exp(-u*1.9);cam.delta_location=[e*(math.sin(2*pi*a*u+p1)+.5*math.sin(2*pi*b*u+p2))*k for a,b,p1,p2,k in((1.1,2.3,0,1,.7),(.7,1.9,.4,2,1.),(1.6,2.6,1.2,0,.9))];cam.keyframe_insert('delta_location',frame=f)
S.view_settings.exposure=1.0
for f,v in((1,2.2),(466,2.2),(480,1.4)):S.view_settings.exposure=v;S.keyframe_insert('view_settings.exposure',frame=f)
K.fix(S)
cp={c.array_index:c for c in K.curves(cam) if c.data_path=='location'}
for f in range(1,N+1,3):
    a=Vector([cp[i].evaluate(f) for i in range(3)]);c=Vector((0,1.30,1.35));d=c-a;d.z=0;d.normalize();sd=Vector((-d.y,d.x,0))
    for l,k in zip(GLOW,(-1,1)):
        l.location=c+d*.40+sd*(.150*k)+Vector((0,0,.165));l.rotation_euler=(c+Vector((0,0,.005))-l.location).to_track_quat('-Z','Y').to_euler();l.keyframe_insert('location',frame=f);l.keyframe_insert('rotation_euler',frame=f)
look.wear(.8,skip=('petal','rose','bronze','gyp','green','tray','foam','黑绒','顶棚','water','velvet','rubber'));look.haze(.004,box=((-.6,.62,.95),(.6,3.4,1.80)))
K.T.finish(K.S.camera)
