"""render script"""
import bpy,sys,os,math,random,bmesh
from mathutils import Vector as V,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import fx01 as fx,text3d as T,look
import numpy as np
D=bpy.data;pi=math.pi;N=600;O=fx.O;R=random.Random(106)
S=fx.init(N)
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'

UPS=((158,176),(192,209),(226,250))
SOB=(300,322,346,352,372,384,402,418,438,450)
SAL=462

fx.hide('状态_01','状态_01_Mel杯倒扣',on=False)
def app(f):
    """render script"""
    with D.libraries.load(os.path.join(HERE,'..','..','sets','props',f+'.blend')) as (a,b):b.collections=[f]
    c=b.collections[0];S.collection.children.link(c);return c
def upd():bpy.context.view_layer.update()
def bake(o,path,fn,a,b,step=1,idx=-1):
    for f in range(int(a),int(b)+1,step):
        v=fn(f)
        if idx>=0:getattr(o,path)[idx]=v
        else:setattr(o,path,v)
        o.keyframe_insert(path,frame=f,index=idx)
    fx.linear(o.id_data)
def vis(o,a=None,b=None):
    """render script"""
    if a is not None:
        o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=int(a))
    if b is not None:
        if a is None:o.hide_render=False;o.keyframe_insert('hide_render',frame=0)
        o.hide_render=True;o.keyframe_insert('hide_render',frame=int(b))
def lathe(name,prof,mat,seg=40,smooth=True):
    me=D.meshes.new(name);vs=[];fs=[]
    for r,z in prof:vs+=[(r*math.cos(i*2*pi/seg),r*math.sin(i*2*pi/seg),z) for i in range(seg)]
    for j in range(len(prof)-1):fs+=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for i in range(seg)]
    me.from_pydata(vs,[],fs);me.materials.append(mat)
    if smooth:me.shade_smooth()
    return fx.link(D.objects.new(name,me))

for n,a in(('CLOCK_hour',(10+35/60)/12),('CLOCK_minute',35/60)):
    o=O(n);o.rotation_mode='XYZ';o.rotation_euler=(0,a*2*pi,0)
o=O('CLOCK_second');o.rotation_mode='XYZ'
for s in range(-1,22):
    for df,k in((-1,s-1),(1,s+.15),(3,s)):o.rotation_euler=(0,(12+k)/60*2*pi,0);o.keyframe_insert('rotation_euler',frame=s*30+df)

KEYS=([(-15,(-2.47,.45,1.215)),(1,(-2.49,.445,1.212)),(24,(-2.48,.47,1.21)),(42,(-2.40,.54,1.20)),(60,(-2.20,.72,1.18)),(78,(-1.90,.90,1.155)),(98,(-1.62,1.12,1.14)),(118,(-1.40,1.55,1.09)),(140,(-1.16,1.90,.93)),(185,(-.99,1.99,.86)),(222,(-.76,1.76,.86)),
  (250,(-.12,1.40,.95)),(285,(.62,1.94,.98)),(320,(.86,2.40,.90)),(400,(.885,2.52,.86)),(446,(.89,2.55,.86)),(468,(.94,2.58,.90)),(488,(1.14,2.80,.99)),(508,(1.56,3.12,1.0)),(532,(1.93,3.40,.99)),(600,(2.06,3.55,.965)),(640,(2.085,3.58,.96))],
 [(-15,(-3.14,.225,1.222)),(1,(-3.14,.232,1.224)),(24,(-3.13,.25,1.228)),(38,(-3.265,0.614,1.2)),(50,(-3.006,1.118,1.165)),(62,(-2.529,1.515,1.13)),(76,(-2.019,1.725,1.11)),(98,(-1.85,1.92,1.105)),(118,(-1.40,2.45,1.03)),(140,(-.12,2.62,.66)),(185,(.20,2.53,.60)),(222,(.27,2.40,.60)),
  (250,(.42,2.8,.70)),(285,(.53,3.22,.77)),(320,(.51,3.27,.765)),(400,(.50,3.28,.762)),(446,(.50,3.28,.764)),(468,(.62,3.4,.80)),(488,(1.75,4.3,1.00)),(508,(2.28,4.50,.83)),(532,(2.345,4.50,.775)),(600,(2.35,4.51,.765)),(640,(2.35,4.51,.765))])
cam=fx.camera(N,
*KEYS,
 lens=[(-15,66),(24,62),(45,50),(62,50),(98,58),(122,52),(150,50),(185,54),(225,50),(285,56),(330,70),(440,78),(464,66),(490,46),(508,49),(535,53),(600,57),(640,58)],
 focus=1.,fstop=4.,shake=1.1,seed=6)
for f in range(SAL-1,SAL+46):
    u=max(0,(f-SAL)/30);a=.011*math.exp(-u*3.2)*min(1,u*8);cam.delta_location=(a*math.sin(u*11.5),a*.7*math.sin(u*9+.8)-a*.5,a*math.sin(u*13.5+.4));cam.keyframe_insert('delta_location',frame=f)
fx.linear(cam)
def cam_at(f):S.frame_set(f);return cam.matrix_world.copy()

KIDS=[o for o in D.objects if o.parent and o.parent.name=='茴香酒_0'];BZ=1.075;glasses=[]
bm=bmesh.new()
for q in range(26):
    a=R.uniform(0,6.3);rr_=.0176 if q%3 else R.uniform(.004,.015);a=R.choice((.6,2.4,4.4))+R.gauss(0,.35) if q%3 else a;bmesh.ops.create_icosphere(bm,subdivisions=2,radius=R.uniform(.00035,.00095),matrix=Matrix.Translation((rr_*math.cos(a),rr_*math.sin(a),.0469)))
me=D.meshes.new('沫');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(fx.mat('沫',(.97,.96,.92),.05,trans=.92,ior=1.12));FOAM=fx.link(D.objects.new('沫',me));FOAM.hide_render=True;FOAM.location.z=-9
def gl(p,rot=0):
    o=fx.link(D.objects.new('排_茴香酒',None));o.location=p;o.rotation_euler=(0,0,rot);glasses.append(o)
    for k in KIDS:n=k.copy();fx.link(n);n.parent=o;n.hide_render=False
    n=FOAM.copy();fx.link(n);n.parent=o;n.hide_render=False;n.location=(0,0,0)
    return o
for o in D.objects:
    if o.parent and o.parent.name.startswith('茴香酒_') and '豆' in o.name:o.location.z=.0128

c_=app('bar_anisette');BAR=O('bar_anisette_ROOT');BAR.location=(-1.95,2.0,1.075);BAR.rotation_euler=(0,0,pi/2);SKIPM={m.material.name for o in c_.all_objects for m in o.material_slots if m.material}
for nm,k in(('台面_接左',.25/.705),('台面_接右',1.145/.705)):
    o=O(nm);sg=-1 if '左' in nm else 1;o.scale.x=k;o.location.x=sg*.8*(1-k)
upd()
for o in list(D.objects):
    if o.name in c_.all_objects or o.parent or o.name.startswith(('吧台小灯','灯_','吧台空杯')):continue
    q=[x for x in [o]+list(o.children_recursive) if x.type in('MESH','CURVE')]
    if not q:continue
    b=[x.matrix_world@V(k) for x in q for k in x.bound_box];lo=[min(v[i] for v in b) for i in range(3)];hi=[max(v[i] for v in b) for i in range(3)]
    if o.name=='吧台_面' or (lo[0]>-2.32 and hi[0]<-1.58 and lo[1]>.9 and hi[1]<4 and lo[2]>1.06 and hi[2]<1.6):
        print('台上撤掉',o.name)
        for x in [o]+list(o.children_recursive):x.hide_render=True
bars=[O(f'杯_{i:02d}') for i in range(1,15)]
def take_cup(o,p,rz=0,flip=False):
    """render script"""
    o.parent=None;o.location=p;o.rotation_mode='XYZ';o.rotation_euler=(pi if flip else 0,0,rz);bars.remove(o);return o
rG=take_cup(O('杯_14'),(.53,3.245,.7185),1.2);aG=take_cup(O('杯_01'),(.335,3.415,.7185),.3);mC=take_cup(O('杯_10'),(2.373,4.381,.7189+.0602),.4,True);glasses+=bars+[rG,aG]
for o in mC.children:
    if not o.name.endswith(('_杯','_玻璃气泡')):o.hide_render=True
    if o.name.endswith('_杯'):o['空']=1.
for a,b in((.36,3.70),(.24,3.72),(-.07,3.60),(.53,3.77),(-.10,3.36),(1.67,.59),(2.25,.62),(1.70,.13)):gl((a,b,.7185),R.uniform(0,6))
upd()
for o in O('Mel的杯_倒扣').children_recursive:o.hide_render=True

liqs={s.material for o in KIDS for s in o.material_slots if s.material and '茴香酒' in s.material.name}
def ripple(m,base,spikes,kr=1500.):
    nt=m.node_tree;Q=nt.nodes;L=nt.links;b=fx.bsdf(m)
    def nd(t,**k):
        n=Q.new(t)
        for a,c in k.items():setattr(n,a,c)
        return n
    def M(op,a,b=None):
        n=nd('ShaderNodeMath',operation=op)
        for i,x in enumerate((a,b)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    sx=nd('ShaderNodeSeparateXYZ');L.new(nd('ShaderNodeTexCoord').outputs['Object'],sx.inputs[0]);x,y=sx.outputs[0],sx.outputs[1]
    r=M('SQRT',M('ADD',M('MULTIPLY',x,x),M('MULTIPLY',y,y)));t=nd('ShaderNodeValue');A=nd('ShaderNodeValue')
    h=M('MULTIPLY',M('ADD',M('SINE',M('SUBTRACT',M('MULTIPLY',r,kr),t.outputs[0])),M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',x,700.),M('MULTIPLY',t.outputs[0],.6))),.5)),A.outputs[0])
    bp=nd('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.001;L.new(h,bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    fx.key(t.outputs[0],'default_value',[(0,0),(N+1,(N+1)*.62)],interp='LINEAR')
    fx.key(A.outputs[0],'default_value',[(f,base(f)+sum(k*math.exp(-(f-g)/d) for g,k,d in spikes if f>=g)) for f in range(0,N+2)],interp='LINEAR')
LM=next(iter(liqs))
def own(e,nm,*a,**k):
    m=LM.copy();m.name=nm
    for c in e.children:
        if '_酒' in c.name:
            c.material_slots[0].link='OBJECT';c.material_slots[0].material=m
            return m,c
def rip(o,fn,k='涟漪'):
    for f in range(0,N+2):o[k]=float(fn(f));o.keyframe_insert(f'["{k}"]',frame=f)
    fx.linear(o)
ringd=lambda f,ts,d:sum(math.exp(-(f-t)/d) for t in ts if f>=t)
ripple(LM,lambda f:.11+.05*fx.wob(f/8,2),[(SAL,.9,16)])
rip(BAR,lambda f:.10+.05*fx.wob(f/8,2)+1.0*ringd(f,(SAL,),16))
rip(rG,lambda f:.03+.02*fx.wob(f/5,4)+.75*ringd(f,SOB,8)+1.4*ringd(f,(SAL,),14))
rip(aG,lambda f:.12+.05*fx.wob(f/4,8)+(.5*ringd(f,[a for u in UPS for a in u],8) if f<SAL else 1.4*ringd(f,(SAL,),40)))
for k,a,ph in(('晃X',.05,0),('晃Y',.035,1.2)):rip(rG,lambda f:a*sum(math.exp(-(f-t)/8)*math.sin((f-t)*.95+ph)*min(1,(f-t)/3) for t in SOB+(SAL,) if f>=t),k)

upd();old=next(o for o in D.objects if o.name.startswith('E61_root'));mc=old.matrix_world.copy()
c_=app('e61_head');O('e61_head_ROOT').matrix_world=mc;SKIPM|={m.material.name for o in c_.all_objects for m in o.material_slots if m.material}
for o in list(D.objects):
    if o.name.startswith('E61_') and not o.name.startswith(('E61_sign','E61_under')):o.hide_render=True
upd()
def dropper(o,p,floor,times,end,grow=16,s0=.25,off=lambda f:V((0,0,0))):
    """render script"""
    def st(f,p_,s,h,fo=None):
        o.location=p_+off(f if fo is None else fo);o.scale=s;o.hide_render=h
        for q in('location','scale','hide_render'):o.keyframe_insert(q,frame=f)
    st(0,p,(s0*2.4,)*3,False)
    for t in times:
        st(t,p,(1,1,1.25),False);n=max(2,round(math.sqrt(2*max(.02,p.z-floor)/9.8)*30))
        for i in range(1,n+1):st(t+i,V((p.x,p.y,max(floor,p.z-4.9*(i/30)**2))),(.9,.9,1.15),False,t)
        st(t+n+1,V((p.x,p.y,floor)),(.01,)*3,True,t);st(t+n+3,p,(.01,)*3,True);st(t+n+4,p,(s0,)*3,False);st(t+n+4+grow,p,(.95,)*3,False)
    st(end,p,(1,)*3,False);fx.linear(o)
    for c in fx.fcurves(o):
        if c.data_path=='hide_render':
            for q in c.keyframe_points:q.interpolation='CONSTANT'
wand=O('e61_steam_tip').matrix_world.translation;wd_=O('e61_steam_tip').matrix_world.to_3x3()@V((0,0,1))
fx.steam(tuple(wand),95,direction=tuple(wd_),speed=.5,rise=.30,size=(.012,.20),life=46,rate=3,density=.34,seed=4,end=70,name='蒸汽')
fx.steam(tuple(mc@V((.05,.03,.55))),130,direction=(0,0,1),speed=.10,rise=.16,size=(.05,.22),life=70,rate=8,density=.16,seed=9,name='热气')
for i,p in enumerate(((.13,3.62,.75),(-.16,3.80,.75))):fx.steam(p,N,direction=(.02,.05,1),speed=.03,rise=.13,size=(.006,.10),life=110,rate=9,density=.13,color=(.75,.82,1),seed=20+i,start=1,name=f'雪茄烟{i}')

ch=O('椅子_Paul_2');cw=ch.matrix_world.copy();ch.rotation_mode='XYZ';b0=ch.location.copy();e0=ch.rotation_euler.copy()
STEP=((UPS[0][0]+3,.10,.05),(UPS[1][0]+3,.11,.07),(UPS[2][0]+2,.12,.08))
def ch_mv(f):
    d=y=t=z=0
    for a,s_,w in STEP:
        u=fx.smooth((f-a)/8);d+=s_*u;y+=w*u
        if a<=f<=a+16:v=f-a;t+=-.055*math.sin(pi*min(1,v/7))*(1 if v<7 else 0)+.012*math.sin(v*1.9)*math.exp(-v/5)
        if a<=f<=a+8:z+=.0022*abs(math.sin((f-a)*2.2))
    return d,y,t,z
def ch_off(f):return V((0,-ch_mv(f)[0],0))
for f in range(140,N+1):
    if f>270:break
    d,y,t,z=ch_mv(f);ch.location=b0+V((.02*y,-d,z));ch.rotation_euler=(e0.x+t,e0.y,e0.z+y);ch.keyframe_insert('location',frame=f);ch.keyframe_insert('rotation_euler',frame=f)
fx.linear(ch)
cu=next(o for o in D.objects if o.parent==ch and '坐垫' in o.name);cu.data=cu.data.copy()
if not cu.data.shape_keys:cu.shape_key_add(name='平')
kd=cu.shape_key_add(name='坐着');zs=[v.co.z for v in cu.data.vertices];zt,zb=max(zs),min(zs)
for v,q in zip(cu.data.vertices,kd.data):
    x,y,z=v.co;h=min(1,max(0,(z-zb)/(zt-zb)));g=sum(math.exp(-((x-a)/.085)**2-((y+.01)/.12)**2) for a in(-.075,.075));e=max(0,1-g)*math.exp(-((x/.19)**4+(y/.19)**4)*.8)
    q.co=(x*(1+.02*h),y*(1+.02*h),z+h*(-.030*min(1.05,g)+.006*e))
def sit(f):
    p=1.
    for u,dn in UPS:
        if u<=f<dn:v=f-u;p=math.exp(-v/2.2)-.16*math.sin(min(v,14)*.75)*math.exp(-v/4)
        elif dn<=f:v=f-dn;p=1-math.exp(-v/1.6)*math.cos(v*.9)
    return p
kd.slider_min=-1;kd.slider_max=2;fx.key(kd,'value',[(f,sit(f)) for f in range(0,300)],interp='LINEAR')

src=O('大衣_黑');k=.80
def dup(o,par=None):
    n=o.copy();fx.link(n);n.parent=par;n.animation_data_clear()
    if par:n.matrix_parent_inverse=o.matrix_parent_inverse.copy()
    for c in o.children:dup(c,n)
    return n
coat=dup(src);coat.parent=None;yaw=cw.to_euler().z
S.frame_set(100);upd();coat.matrix_world=Matrix.LocRotScale(cw@V((0,.185,.075)),Euler((0,0,yaw)),V(src.matrix_world.to_scale())*k);upd()
cv=[]
for o in [coat]+list(coat.children_recursive):
    if o.type=='MESH':cv+=[o.matrix_world@v.co for v in o.data.vertices]
print('大衣',len(cv),min(v.z for v in cv) if cv else None,max(v.z for v in cv) if cv else None)
w=coat.matrix_world.copy();coat.parent=ch;coat.matrix_parent_inverse=ch.matrix_world.inverted();coat.matrix_world=w
low=min(v.z for v in cv);hem=[v for v in cv if v.z<low+.05 and v.y<cw.translation.y+.0] or [v for v in cv if v.z<low+.05]
for m in {s_.material for o in [coat]+list(coat.children_recursive) if o.type=='MESH' for s_ in o.material_slots if s_.material}:
    nt=m.node_tree;Q=nt.nodes;L=nt.links;b=fx.bsdf(m);bc=b.inputs['Base Color'];tc=Q.new('ShaderNodeTexCoord');n1=Q.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=420;n1.inputs['Detail'].default_value=4;n2=Q.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=46;n2.inputs['Detail'].default_value=5;w_=Q.new('ShaderNodeTexWave');w_.bands_direction='DIAGONAL';w_.inputs['Scale'].default_value=130;w_.inputs['Distortion'].default_value=2.5
    for q in(n1,n2,w_):L.new(tc.outputs['Object'],q.inputs['Vector'])
    ad=Q.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';L.new(w_.outputs['Fac'],ad.inputs[0]);ad.inputs[1].default_value=.45;L.new(n1.outputs[0],ad.inputs[2]);mr=Q.new('ShaderNodeMapRange');L.new(ad.outputs[0],mr.inputs[0]);mr.inputs[1].default_value=.35;mr.inputs[2].default_value=1.05;mr.inputs[3].default_value=.012;mr.inputs[4].default_value=.055
    m2=Q.new('ShaderNodeMath');m2.operation='MULTIPLY';L.new(mr.outputs[0],m2.inputs[0]);m3=Q.new('ShaderNodeMapRange');L.new(n2.outputs[0],m3.inputs[0]);m3.inputs[1].default_value=.3;m3.inputs[2].default_value=.7;m3.inputs[3].default_value=.65;m3.inputs[4].default_value=1.3;L.new(m3.outputs[0],m2.inputs[1])
    cc=Q.new('ShaderNodeCombineColor')
    for i_ in range(3):L.new(m2.outputs[0],cc.inputs[i_])
    for l_ in list(bc.links):L.remove(l_)
    L.new(cc.outputs[0],bc);bp=Q.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.0012;L.new(ad.outputs[0],bp.inputs['Height'])
    if b.inputs['Normal'].is_linked:L.new(b.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
    L.new(bp.outputs[0],b.inputs['Normal']);b.inputs['Sheen Weight'].default_value=.45;b.inputs['Sheen Roughness'].default_value=.4;b.inputs['Sheen Tint'].default_value=(1,.9,.8,1)
hem.sort(key=lambda v:v.x);wet=fx.mat('雪水',(.9,.95,1),.02,trans=1.,ior=1.33);puds=[]
pm=fx.mat('水洼',(.030,.027,.024),.03);pb=fx.bsdf(pm);pb.inputs['Specular IOR Level'].default_value=.9
for i,(q,ts) in enumerate(((.12,(133,170,216)),(.5,(147,201)),(.86,(140,184,222)))):
    p=hem[int(q*(len(hem)-1))];p=V((p.x,p.y,min(v.z for v in hem if abs(v.x-p.x)<.03)));o=lathe('雪水滴',[(.00005,.0075),(.0014,.004),(.0032,0),(.0034,-.0024),(.0024,-.0046),(.00005,-.0055)],wet,20);dropper(o,p,.004,ts,N,14,off=ch_off);puds.append(p)
    n=40;me=D.meshes.new('水洼');rr=[(.075+.05*q)*(1+.28*math.sin(a*2+i)+.16*math.sin(a*5+i*2)+.07*math.sin(a*9)) for a in(j*2*pi/n for j in range(n))]
    me.from_pydata([(p.x,p.y,.0032+i*.0003)]+[(p.x+rr[j]*1.25*math.cos(j*2*pi/n),p.y-.02+rr[j]*math.sin(j*2*pi/n),.0022+i*.0003) for j in range(n)],[],[(0,1+j,1+(j+1)%n) for j in range(n)]);me.materials.append(pm);fx.link(D.objects.new('水洼',me))
    for t in ts:
        g=lathe('水圈',[(.0,.0),(.92,.0),(.96,.05),(1,.0)],pm,36);g.location=V((p.x,p.y,.0040))+ch_off(t);fl=t+max(2,round(math.sqrt(2*max(.02,p.z)/9.8)*30))
        for f,s,z in((fl,.004,.03),(fl+14,.075,.004)):g.scale=(s,s,z);g.keyframe_insert('scale',frame=f)
        vis(g,fl,fl+14)

gold=fx.mat('表金',(.83,.52,.17),.18,1);blk=fx.mat('表盘',(.008,.008,.009),.12);wt=fx.mat('刻度',(.8,.78,.7),.4,emit=(1,.95,.8),strength=.15)
we=fx.link(D.objects.new('金表',None));we.location=(.155,3.175,.7185)
def part(o,p=(0,0,0),r=(0,0,0),par=we):o.parent=par;o.location=p;o.rotation_euler=r;return o
def rbox(nm,sx,sy,sz,m,bev=.0004):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=(sx,sy,sz),verts=bm.verts);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES');me=D.meshes.new(nm);bm.to_mesh(me);bm.free();me.materials.append(m);me.shade_smooth();return fx.link(D.objects.new(nm,me))
tl=(0,-.42,0)
wc=part(fx.link(D.objects.new('表头',None)),(0,-.0215,.0235),(1.18,0,0))
part(lathe('表壳',[(.0001,-.005),(.017,-.005),(.0195,-.003),(.0202,.001),(.0196,.0042),(.0186,.0052),(.0168,.0052),(.0165,.0044)],gold,48),par=wc)
part(lathe('表盘',[(.0166,.0042),(.0001,.0042)],blk,48),par=wc)
for q in range(12):a=q*pi/6;part(rbox('刻',.0012,.0032,.0004,wt,.0001),(.0134*math.sin(a),.0134*math.cos(a),.0044),(0,0,-a),wc)
for ln_,a in((.0085,-1.02),(.0125,.46)):part(rbox('针',.0009,ln_,.0003,wt,.0001),(ln_*.42*math.sin(a),ln_*.42*math.cos(a),.0048),(0,0,-a),wc)
for a,rr in((.0062,.7),(.0062,2.3),(.0062,3.9)):part(lathe('小盘',[(.0034,.00435),(.0030,.0046),(.0028,.00435)],gold,24),(a*math.cos(rr),a*math.sin(rr),0),par=wc)
part(lathe('表冠',[(.0001,.0),(.003,.0),(.003,.004),(.0001,.004)],gold,16),(.0195,0,0),(0,pi/2,0),wc)
for q in range(22):
    a=q/22*2*pi;x_=.0290*math.cos(a);z_=.0225*math.sin(a)
    if abs(((a-3.5+pi)%(2*pi))-pi)<.42:continue
    for sx,wd in((-1,.0052),(0,.0062),(1,.0052)):part(rbox('链',wd,.0078,.0024,gold,.0005),(sx*.0061,x_*.95,z_+.0235),(math.atan2(.0225*math.cos(a),-.0290*math.sin(a)),0,0))
we.rotation_mode='XYZ'
def wq(f):
    k=.25+sum(1.0*math.exp(-(f-t)/7) for u in UPS for t in u if f>=t);return (0,.010*k*math.sin(f*2.3),.55+.012*k*math.sin(f*1.7))
bake(we,'rotation_euler',wq,110,270)
tis=fx.mat('纸巾',(.86,.85,.82),.95);tb=fx.bsdf(tis);tb.inputs['Subsurface Weight'].default_value=.25;tb.inputs['Subsurface Radius'].default_value=(.004,.004,.004)
from mathutils import noise
def sheet(nm,fn,n=60,m=None,th=.00025):
    vs=[];fs=[]
    for i in range(n+1):
        for j in range(n+1):vs.append(fn(i/n*2-1,j/n))
    for i in range(n):
        for j in range(n):a=i*(n+1)+j;fs.append((a,a+n+1,a+n+2,a+1))
    me=D.meshes.new(nm);me.from_pydata(vs,[],fs);me.materials.append(m or tis);me.shade_smooth();o=fx.link(D.objects.new(nm,me));q=o.modifiers.new('厚','SOLIDIFY');q.thickness=th;return o

bx=fx.link(D.objects.new('抽纸盒',None));bx.location=(.520,3.475,.7187);bx.rotation_euler=(0,0,.42)
mbx=fx.mat('LOOK_纸盒',(.16,.30,.33),.55);nt=mbx.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=62;vo.inputs['Randomness'].default_value=.0;rp=nt.nodes.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].color=(.78,.62,.36,1);e[0].position=.16;e[1].color=(.055,.16,.18,1);e[1].position=.20;q=e.new(.40);q.color=(.055,.16,.18,1);q=e.new(.43);q.color=(.70,.66,.55,1)
nt.links.new(tc.outputs['Object'],vo.inputs['Vector']);nt.links.new(vo.outputs['Distance'],rp.inputs[0]);nt.links.new(rp.outputs[0],fx.bsdf(mbx).inputs['Base Color'])
W2=.0555;bxo=rbox('盒',W2*2,W2*2,.108,mbx,.0012);bxo.parent=bx;bxo.location=(0,0,.054)
blk2=fx.mat('盒口',(.01,.01,.01),.9);q=lathe('口',[(.0001,0),(.028,0)],blk2,40);q.parent=bx;q.scale=(1,.62,1);q.location=(0,0,.1083)
rim=lathe('口边',[(.0275,0),(.0285,.0007),(.0296,0)],tis,48);rim.parent=bx;rim.scale=(1,.62,1);rim.location=(0,0,.1082)
def pull(u,v):
    w=.011+.046*fx.smooth(v)**.8;x=u*w;fo=.0085*(1-.35*v)*math.sin(u*6.2+.6)+.004*math.sin(u*13+v*2);y=fo+.022*v*v*(u*.7+.15)+.0025*noise.noise(V((u*3,v*4,1)))
    z=-.006+.082*v*(1-.22*u*u)+.010*v*max(0,1-abs(u-.35)*2.2)-.030*max(0,v-.55)*max(0,u-.35)*3+.003*noise.noise(V((u*4,v*5,7)));return (x+.004*v*math.sin(v*4),y,z)
pt=sheet('抽出来的纸巾',pull,70);pt.parent=bx;pt.location=(0,0,.1085);pt.rotation_mode='XYZ'
bake(pt,'rotation_euler',lambda f:(.030*fx.wob(f/16,3)+.09*sum(math.exp(-(f-t)/7)*math.sin((f-t)*.8) for t in SOB+(SAL,) if f>=t),.022*fx.wob(f/19,6),.02*fx.wob(f/23,9)),236,SAL+40)

def used(u,v):
    v=v*2-1;p=V((u*1.5,v*1.5,3.7));rg=(1-abs(noise.noise(p)))**5*.020+(1-abs(noise.noise(p*2.2+V((4,1,0)))))**6*.011;ed=max(abs(u),abs(v));return (u*.043*(1-.10*math.sin(v*4)),v*.036*(1+.12*math.sin(u*3)),.0006+rg*(1-.55*ed**4)+.0035*max(0,noise.noise(V((u*2.4,v*2.4,9)))))
us=sheet('用过的纸巾',used,80);us.location=(.405,3.265,.7187);us.rotation_euler=(0,0,.5)

T.narr('圣福尔图纳托互助会，一个黑手党家族的总部。',1,103)
SX=dict(loc=(0,0,-5),light=False)
T.speak('有人','你没事吧？',en='You okay?',start=109,dur=36,**SX)
T.name_card('Anthony',151,232);T.speak('Anthony','这是守灵，我还能好到哪里去？',en="It's a wake. How okay am I supposed to be?",start=151,dur=81,**SX)
T.speak('Richie','Mel 以前常说，做我们这一行的只有两种人……',en='Mel used to say, there are only two kinds of guys in this business…',start=236,dur=112,**SX)
T.speak('Richie','后面我忘了。',en='I forget how it goes.',start=354,dur=41,**SX)
T.speak('Richie','但是他说得真的特别好。',en='But it was really good.',start=399,dur=59,**SX)
T.speak('众人','Salute！祝你健康！',en='',start=SAL,dur=48,**SX)
S.frame_set(SAL)

for i,o in enumerate(glasses):
    o.rotation_mode='XYZ';b=o.location.copy();e=o.rotation_euler.copy();near=b.z<1 and b.y>2 and o not in bars
    t=SAL+(13+int((b.x+.1)*14+(b.y-3.1)*9) if near else 15+R.randrange(34));dr=R.choice((-1,1));lean=R.uniform(-.10,.10)
    if o is rG:t=SAL+11
    o.keyframe_insert('location',frame=SAL-4);o.keyframe_insert('rotation_euler',frame=SAL-4)
    for f in range(SAL-3,t+14):
        v=f-SAL;h=.030*max(0,1-((v+0)/3.2)**2) if v<=3 else .0035*abs(math.sin((v-3)*.8))*math.exp(-(v-3)/4);a=lean*max(0,1-(v/3.2)**2) if v<=3 else 0;q=a;z=h
        if f>=t and o is not aG and o not in bars:
            u=min(1,(f-t)/6);q=dr*.5*math.sin(pi*u)*(1-u*.4)+.05*math.sin((f-t)*1.7)*math.exp(-(f-t)/3.5)*min(1,max(0,f-t-5));z=.055*math.sin(pi*u)**.8*(1-u*.35)+(.0010*abs(math.sin((f-t-6)*1.6))*math.exp(-(f-t-6)/2.5) if f>t+6 else 0)
        M=Euler((e.x+q,e.y,e.z)).to_matrix();c=V((0,0,.0326));o.location=b+c+V((0,0,z))-M@c;o.rotation_euler=(e.x+q,e.y,e.z);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    fx.linear(o)
    for c in o.children:
        if o is not aG and o not in bars and any(k in c.name for k in('_酒','沫','_细泡','_豆')):vis(c,None,t+2)
        if o is rG and c.name.endswith('_杯'):c['空']=0.;c.keyframe_insert('["空"]',frame=t+1);c['空']=1.;c.keyframe_insert('["空"]',frame=t+2)

for i in range(5):
    o=O(f'灯架_{i}');b=o.rotation_euler.copy();o.rotation_mode='XYZ'
    def sw(f,b=b,i=i):
        u=(f-SAL-1)/30;a=.075*math.exp(-u*1.1) if u>0 else 0
        return (b.x+a*.35*math.sin(u*11+i),b.y+a*math.sin(u*8.2+i*.7),b.z)
    o.rotation_euler=b;o.keyframe_insert('rotation_euler',frame=0);bake(o,'rotation_euler',sw,SAL,N+1)
for nm,a,sd in(('教皇像',.075,1),('歌手签名照',-.05,2),('1977全队合影',.03,3),('老照片_0',-.05,4),('老照片_1',.08,5),('老照片_2',-.035,6),('老照片_3',.06,7)):
    o=D.objects.get(nm)
    if not o:print('没有',nm);continue
    if o.rotation_mode=='QUATERNION':o.rotation_mode='XYZ'
    b=o.rotation_euler.copy();q=b.to_quaternion()
    o.keyframe_insert('rotation_euler',frame=SAL)
    for f in range(SAL+1,SAL+60,1):
        u=(f-SAL)/30;v=a*(1-math.exp(-u*9)*math.cos(u*21));o.rotation_euler=(q@Euler((0,v,0)).to_quaternion()).to_euler('XYZ',b);o.keyframe_insert('rotation_euler',frame=f)
    fx.linear(o)

mg=mC;P=V((2.373,4.381,.7187));LY=-10.02
def lamp_x(f):
    if f<=SAL+60:return fx.hermite([(SAL-14,-.42),(SAL,-.10),(SAL+14,.27),(SAL+26,.60),(SAL+38,.90),(SAL+48,1.05),(SAL+60,1.10)],f)
    return 1.10-.5*2.3*((f-SAL-60)/30)**2
SLIT=dict(门缝锁边=(1.456,-5.63,1.02),门缝合页边=(2.384,-5.63,1.02),窗膜右边=(.700,-5.62,1.02),窗膜中梃=(-.470,-5.62,1.02))
def gobo(l,a,w,bars_):
    """render script"""
    l.use_nodes=True;nt=l.node_tree;Q=nt.nodes;L=nt.links;em=next(n for n in Q if n.type=='EMISSION');tc=Q.new('ShaderNodeTexCoord');sp=Q.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Normal'],sp.inputs[0])
    def M(op,a,b=None):
        n=Q.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate((a,b)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    y=M('DIVIDE',sp.outputs[1],M('ABSOLUTE',sp.outputs[2]));x=M('DIVIDE',sp.outputs[0],M('ABSOLUTE',sp.outputs[2]));t=None
    for c,hw in bars_:
        n=Q.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';L.new(M('ABSOLUTE',M('SUBTRACT',y,c)),n.inputs[0]);n.inputs[1].default_value=hw*.35;n.inputs[2].default_value=hw*1.7;n.inputs[3].default_value=.10;t=n.outputs[0] if t is None else M('MULTIPLY',t,n.outputs[0])
    cx=Q.new('ShaderNodeCombineXYZ');L.new(M('MULTIPLY',x,30.),cx.inputs[0]);L.new(M('MULTIPLY',y,9.),cx.inputs[1]);nz=Q.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=3.;L.new(cx.outputs[0],nz.inputs['Vector']);n=Q.new('ShaderNodeMapRange');L.new(nz.outputs[0],n.inputs[0]);n.inputs[1].default_value=.32;n.inputs[2].default_value=.62;n.inputs[3].default_value=.55;L.new(M('MULTIPLY',t,n.outputs[0]),em.inputs['Strength'])
def beam(name,slit,dx,dy,z,energy,color,half,on,x_of):
    """render script"""
    p=V(slit);o=fx.spot(name,p,p+V((0,1,0)),energy,color,36,1.,.035);gobo(o.data,0,0,((.075,.012),(-.115,.012),(.215,.014)));half*=1.7;o.rotation_mode='QUATERNION';o.visible_camera=False;l=None
    o.scale=(math.tan(math.radians(half))/math.tan(math.radians(18)),1,1);o.data.cycles.is_caustics_light=True
    for f in range(on[0]-1,on[1]+2):
        d=p-V((x_of(f)+dx,LY+dy,z));d=V((d.x,d.y,.02*d.y));q=d.to_track_quat('-Z','Y')
        if l and q.dot(l)<0:q.negate()
        l=q.copy();o.rotation_quaternion=q;o.keyframe_insert('rotation_quaternion',frame=f)
        a=min(1,max(0,(f-on[0])/4))*min(1,max(0,(on[1]-f)/6));k=(d.y/d.length)**2;o.data.energy=energy*a*k;o.data.keyframe_insert('energy',frame=f)
    fx.linear(o);fx.linear(o.data);return o
W_=(1,.87,.66);on=(SAL,SAL+96)
beam('车灯_门左',SLIT['门缝锁边'],0,0,.72,15000,W_,1.6,on,lamp_x)
beam('车灯_门左2',SLIT['门缝锁边'],.06,-1.46,.72,8000,W_,1.1,on,lamp_x)
beam('车灯_门右',SLIT['门缝合页边'],0,0,.72,4000,W_,.8,on,lamp_x)
beam('车灯_窗右',SLIT['窗膜右边'],0,0,.72,8000,W_,1.2,on,lamp_x)
beam('车灯_窗中',SLIT['窗膜中梃'],0,0,.72,4000,W_,.9,on,lamp_x)
RED=(1,.035,.012);tl=lambda f:lamp_x(f)+6.35;ron=(SAL+96,SAL+134)
beam('尾灯_门',SLIT['门缝锁边'],0,.1,.95,7500,RED,4.2,ron,tl);beam('尾灯_窗',SLIT['窗膜右边'],0,.1,.95,5000,RED,4.2,ron,tl)
for f in range(SAL,SAL+131,10):
    q=V(SLIT['门缝锁边']);d=q-V((lamp_x(f),LY,.72));t=min((3.59-q.x)/d.x if d.x>1e-6 else 99,(5.59-q.y)/d.y);h=q+d*t;print('光斑',f,'灯x',round(lamp_x(f),2),'落在',round(h.x,2),round(h.y,2),'Mel桌那条线上 x',round(q.x+d.x*(4.38-q.y)/d.y,2))

PB=os.path.join(HERE,'..','..','sets','props_0106.blend')
with D.libraries.load(PB) as (a,b):b.images=[i for i in a.images if i.startswith('P06_')];pass
IM={i.name.split('.')[0]:i for i in b.images};lemon=None
def scan(name,pre,rot,coat=0,spec=.5):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;L=nt.links;b=fx.bsdf(m);tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping')
    L.new(tc.outputs['UV'],mp.inputs[0])
    for k,s_ in(('c','Base Color'),('r','Roughness'),('n',None)):
        t=nt.nodes.new('ShaderNodeTexImage');t.image=IM[f'P06_{pre}_{k}'];t.interpolation='Cubic' if k=='c' else 'Linear';L.new(mp.outputs[0],t.inputs[0])
        if s_:L.new(t.outputs[0],b.inputs[s_])
        else:n=nt.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=1.;L.new(t.outputs[0],n.inputs['Color']);L.new(n.outputs[0],b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.16;b.inputs['Specular IOR Level'].default_value=spec;return m
mf=scan('LOOK_绒布','felt',0,0,.15);fx.bsdf(mf).inputs['Sheen Weight'].default_value=.35;fx.bsdf(mf).inputs['Sheen Tint'].default_value=(.6,.75,.6,1);fx.bsdf(mf).inputs['Sheen Roughness'].default_value=.45
def skin(o,m,bar,z):
    """render script"""
    x0,y0,x1,y1=bar;me=D.meshes.new('皮');me.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)]);uv=me.uv_layers.new(name='UV')
    long=(y1-y0)>1.5
    for i,(u,v) in enumerate(((0,0),(0,1),(1,1),(1,0)) if long else ((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=(u,1-v) if long else (u,v)
    me.materials.append(m);q=fx.link(D.objects.new('皮',me));return q
for k,ang in(('Mel',0),('Paul',pi),('C',pi/2)):
    o=O(f'牌桌_{k}_绒布');mw=o.matrix_world;c=[V(q) for q in o.bound_box];zt=max(q.z for q in c);q=skin(None,mf,(min(v.x for v in c),min(v.y for v in c),max(v.x for v in c),max(v.y for v in c)),zt+.0002);q.matrix_world=mw
    for d_ in q.data.uv_layers[0].data:
        u,v=d_.uv[0]-.5,d_.uv[1]-.5;d_.uv=(u*math.cos(ang)-v*math.sin(ang)+.5,u*math.sin(ang)+v*math.cos(ang)+.5)
ves=O('Mel的灰毛线背心')
for sl in ves.material_slots:
    if sl.material and '毛线' in sl.material.name:
        m=sl.material;nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=IM['P06_knitted_fleece'];t.projection='BOX';t.projection_blend=.3;mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(5.5,)*3
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],t.inputs[0]);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.0016;nt.links.new(t.outputs[0],bp.inputs['Height'])
        b=fx.bsdf(m);old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None
        if old:nt.links.new(old,bp.inputs['Normal'])
        nt.links.new(bp.outputs[0],b.inputs['Normal']);b.inputs['Sheen Weight'].default_value=.6;pm_=m
bm=bmesh.new();vs=ves.data.vertices;mw=ves.matrix_world
for q in range(420):
    v=vs[R.randrange(len(vs))];p=mw@(v.co+v.normal*.0055);n0=len(bm.verts);bmesh.ops.create_icosphere(bm,subdivisions=1,radius=R.uniform(.0008,.0019),matrix=Matrix.Translation(p)@Euler((R.random()*3,R.random()*3,0)).to_matrix().to_4x4()@Matrix.Diagonal((1.3,.9,.8,1)))
me=D.meshes.new('起球');bm.to_mesh(me);bm.free();me.materials.append(pm_);fx.link(D.objects.new('起球',me))

for m in {s_.material for o in D.objects for s_ in o.material_slots if s_.material and s_.material.name.startswith('小酒杯玻璃')}:
    nt=m.node_tree
    for b in [n for n in nt.nodes if n.type in('BSDF_PRINCIPLED','BSDF_GLASS')]:
        tc=nt.nodes.new('ShaderNodeTexCoord');n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=55;n1.inputs['Detail'].default_value=3;n1.inputs['Distortion'].default_value=1.2;w=nt.nodes.new('ShaderNodeTexWave');w.wave_type='RINGS';w.inputs['Scale'].default_value=260;w.inputs['Distortion'].default_value=5;w.inputs['Detail'].default_value=1
        a=nt.nodes.new('ShaderNodeMapRange');a.interpolation_type='SMOOTHSTEP';a.inputs[1].default_value=.53;a.inputs[2].default_value=.66;c=nt.nodes.new('ShaderNodeMath');c.operation='MULTIPLY';d=nt.nodes.new('ShaderNodeMath');d.operation='MULTIPLY_ADD';d.inputs[1].default_value=.30;d.inputs[2].default_value=.008
        for q in(n1,w):nt.links.new(tc.outputs['Object'],q.inputs['Vector'])
        nt.links.new(n1.outputs[0],a.inputs[0]);nt.links.new(a.outputs[0],c.inputs[0]);nt.links.new(w.outputs['Fac'],c.inputs[1]);nt.links.new(c.outputs[0],d.inputs[0]);nt.links.new(d.outputs[0],b.inputs['Roughness'])

coin=[fx.mat('铜币',(.42,.20,.10),.34,1),fx.mat('镍币',(.55,.53,.49),.30,1)];mw_=fx.mat('火柴梗',(.62,.44,.24),.8);mh=fx.mat('火柴头',(.03,.02,.018),.95);mr_=fx.mat('火柴头红',(.45,.03,.02),.7);nap=fx.mat('餐巾',(.78,.76,.70),.95);pee=fx.mat('柠檬皮',(.80,.52,.05),.45);fx.bsdf(pee).inputs['Subsurface Weight'].default_value=.3;fx.bsdf(pee).inputs['Subsurface Radius'].default_value=(.004,.003,.001)
def coin_(x,y,z,i,tilt=0):
    r_=(.00955,.0121,.0106,.00895)[i%4];o=lathe('硬币',[(.0001,0),(r_*.96,0),(r_,.0002),(r_,.0014),(r_*.96,.0017),(r_*.90,.0017),(r_*.88,.0013),(.0001,.0014)],coin[0 if i%4==0 else 1],40);o.location=(x,y,z);o.rotation_euler=(tilt,0,R.uniform(0,6));return o
def match(x,y,z,a,burnt):
    o=rbox('火柴',.040,.0019,.0019,mw_,.0002);o.location=(x,y,z+.001);o.rotation_euler=(0,0,a);h_=lathe('头',[(.0001,-.0016),(.0014,-.0008),(.0016,.0006),(.0009,.0026),(.0001,.003)],mh if burnt else mr_,12);h_.parent=o;h_.location=(.0195,0,0);h_.rotation_euler=(0,pi/2,0)
    if burnt:q=rbox('焦',.013,.00205,.00205,mh,.0002);q.parent=o;q.location=(.0140,0,.0001)
def napkin(x,y,z,a,sd,s_=.062):
    n=26;vs_=[];f_=[]
    for i in range(n+1):
        for j in range(n+1):
            u,v=i/n*2-1,j/n*2-1;h_=.0035*abs(noise.noise(V((u*1.6+sd,v*1.6,sd))))+.010*max(0,(abs(u)+abs(v)-1.25))**1.5*(1+noise.noise(V((u,v,sd*3))))+.0012*(1-min(1,abs(u)*14))+.0012*(1-min(1,abs(v)*14));vs_.append((u*s_,v*s_,h_+.0004))
    for i in range(n):
        for j in range(n):a_=i*(n+1)+j;f_.append((a_,a_+n+1,a_+n+2,a_+1))
    me=D.meshes.new('餐巾');me.from_pydata(vs_,[],f_);me.materials.append(nap);me.shade_smooth();o=fx.link(D.objects.new('餐巾',me));o.location=(x,y,z);o.rotation_euler=(0,0,a);q=o.modifiers.new('厚','SOLIDIFY');q.thickness=.0006;return o
def peel(x,y,z,a,turn):
    n=44;vs_=[];f_=[]
    for i in range(n+1):
        t=i/n;th=t*turn;rr=.019*(1-.25*t);wd=.0055*math.sin(pi*min(1,t*1.04+.02))**.4
        for k in(-1,-.4,.4,1):
            vs_.append((rr*math.cos(th)+k*wd*.35*math.cos(th),rr*math.sin(th)+k*wd*.35*math.sin(th),.0065+.013*t*(1-t)*2+k*wd*.8+.0015*math.sin(th*3)))
    for i in range(n):
        for k in range(3):q=i*4+k;f_.append((q,q+4,q+5,q+1))
    me=D.meshes.new('柠檬皮');me.from_pydata(vs_,[],f_);me.materials.append(pee);me.shade_smooth();o=fx.link(D.objects.new('柠檬皮',me));o.location=(x,y,z);o.rotation_euler=(0,0,a);q=o.modifiers.new('厚','SOLIDIFY');q.thickness=.0018;o.modifiers.new('细','SUBSURF').render_levels=1
drp=fx.mat('酒珠',(.96,.97,.96),.02,trans=1.,ior=1.35)
for i in range(60):
    q=lathe('酒珠',[(.0001,.0009),(.0016,.0007),(.0027,.0002),(.0030,0)],drp,18);k_=R.uniform(.4,1.7);q.scale=(k_*R.uniform(.8,1.5),k_,k_);c=R.choice(bars);p_=c.matrix_world.translation;q.location=(p_.x+R.gauss(0,.026),p_.y+R.gauss(0,.026),1.0754)

for i in range(6):match(.40+R.gauss(0,.04),3.36+R.gauss(0,.05),.7190,R.uniform(0,3),True)
for i in range(7):coin_(.60+R.gauss(0,.012),3.30+R.gauss(0,.022),.7190+.0017*(i%2),R.randrange(4))

def tubem(nm,col,st_):
    m=D.materials.new(nm);m.use_nodes=True;nt=m.node_tree;b=fx.bsdf(m);b.inputs['Base Color'].default_value=(.7,.72,.66,1);b.inputs['Roughness'].default_value=.25
    tc=nt.nodes.new('ShaderNodeTexCoord');sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sp.inputs[0]);rp=nt.nodes.new('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].color=(.9,.25,.06,1);e[1].position=.12;e[1].color=(*col,1);q=e.new(.05);q.color=(.12,.07,.04,1);q=e.new(.90);q.color=(*col,1);q=e.new(.96);q.color=(.16,.08,.04,1);q=e.new(1.);q.color=(.9,.25,.06,1)
    nt.links.new(sp.outputs[1],rp.inputs[0]);nt.links.new(rp.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=st_;return m,b.inputs['Emission Strength']
kt,ks=tubem('LOOK_灯管主光',(.70,1.,.60),24.);dt,_=tubem('LOOK_灯管暗',(.75,.95,.70),1.5)
for o in D.objects:
    if o.name.startswith('灯管_') and o.type=='MESH':o.material_slots[0].link='OBJECT';o.material_slots[0].material=kt if o.name.startswith('灯管_4_左') else dt
rr=random.Random(12);f=0;fl=[]
def bright(f):
    k=1+.04*fx.wob(f/3,3)
    for a,b_ in((36,41),(104,113),(196,201),(333,341),(SAL,SAL+7),(578,583)):
        if a<=f<b_:k*=rr.choice((.12,.25,.9,.35))
    return k
fx.key(ks,'default_value',[(f,24.*bright(f)) for f in range(0,N+2)],interp='CONSTANT')
lm=[o for o in D.objects if o.name.startswith('吧台小灯') and o.type=='EMPTY'][0];lm.location=(-2.17,2.50,1.075);pl=O('灯_吧台小灯');pl.location=(-2.17,2.50,1.385);pl.data.energy=26;pl.data.color=(1,.56,.24);pl.data.shadow_soft_size=.028
for o in lm.children_recursive:
    for s_ in o.material_slots:
        if s_.material and '灯罩' in s_.material.name:fx.bsdf(s_.material).inputs['Emission Strength'].default_value=3.2

ms=fx.mat('LOOK_灯罩外',(.018,.055,.040),.28);mi_=fx.mat('LOOK_灯罩里',(.86,.80,.66),.45,emit=(1,.62,.28),strength=1.3);mbu=fx.mat('LOOK_灯泡',(1,.8,.5),.3,emit=(1,.66,.32),strength=26);mco=fx.mat('LOOK_灯绳',(.02,.018,.016),.7);WARM=(1,.60,.27);pend=[]
def pendant(nm,x,y,z,w,on=True):
    r_=fx.link(D.objects.new('吊灯_'+nm,None));r_.location=(x,y,2.44);h=2.44-z
    for o in(lathe('罩外',[(.022,.150),(.030,.146),(.050,.128),(.110,.070),(.158,.012),(.165,0)],ms,56),lathe('罩里',[(.163,.0008),(.155,.013),(.107,.069),(.048,.125),(.020,.142)],mi_,56),lathe('灯头',[(.0001,.185),(.017,.18),(.021,.15),(.019,.10)],mco,24),lathe('泡',[(.0001,.022),(.018,.028),(.029,.048),(.024,.076),(.013,.10)],mbu,24),lathe('绳',[(.0032,.18),(.0032,h)],mco,8)):o.parent=r_;o.location=(0,0,-h)
    l=fx.spot('灯_吊_'+nm,(0,0,0),(0,0,-1),w,WARM,140,.35,.028);l.parent=r_;l.location=(0,0,-h+.012);l.rotation_euler=(0,0,0);pend.append(r_);r_.rotation_mode='XYZ'
    def sw(f,i=len(pend)):
        u=(f-SAL-1)/30;a=.12*math.exp(-u*.8)*min(1,u*5) if u>0 else 0;b=.004*math.sin(f/30*2.1+i);return (b+a*.5*math.sin(u*3.7+i),b+a*math.sin(u*3.7),0)
    bake(r_,'rotation_euler',sw,0,N+1,2);return l
pendant('Paul',.20,3.56,1.40,34);pendant('Mel',2.52,4.42,1.42,15);pendant('C',1.95,.35,1.45,40)
def soft(nm,p,t,sx,sy,w,c=WARM):
    o=fx.area(nm,p,t,sx,w,c,sy);o.visible_camera=False;o.visible_glossy=False;return o

o=fx.area('主_咖啡机',(-2.74,.98,1.62),(-3.13,.22,1.21),.30,9,(1,.66,.34),.16);o.visible_camera=False
o=fx.area('主_咖啡机冷边',(-2.95,-.52,1.45),(-3.12,.2,1.2),.12,2.2,(.62,.90,.78),.5);o.visible_camera=False

o=fx.spot('主_大衣轮廓',(1.25,1.62,1.62),(.27,2.45,.62),70,WARM,42,.6,.05);o.visible_camera=False
o=fx.spot('主_大衣背',(-.55,.75,1.75),(.27,2.42,.55),34,(.70,.92,.80),36,.7,.10);o.visible_camera=False

soft('主_酒背光',(.22,3.80,.90),(.53,3.245,.75),.16,.34,1.1);soft('主_Mel杯背光',(2.72,4.86,.92),(2.373,4.381,.75),.14,.36,.8)
look.lowkey(key=['灯_吧台小灯','车灯','尾灯','灯_吊','主_'],fill=.08)
look.wear(.6,skip=('LOOK','E61','豆','WP_IMG','WP_glass','表','毛线','纸巾',*SKIPM))
look.haze(.009,box=((-3.55,-5.5,.02),(3.55,5.55,2.33)))
gc=V(P)+V((0,0,.034));rgp=V((.53,3.245,.755));gau=mc@V((.298,-.075,.38))
look.camera(cam,focus=[(1,gau),(36,gau),(62,V((-1.82,1.40,1.115))),(92,V((-1.80,1.72,1.115))),(114,V((-1.76,1.93,1.115))),(142,V((.12,2.58,.54))),(236,V((.25,2.3,.6))),(276,rgp),(SAL+4,rgp),(SAL+22,V((2.4,5.2,1.2))),(SAL+42,gc),(N,gc)],depth=.11,frames=(1,N))
for o in D.objects:
    if o.parent==mg and o.type=='MESH':o.cycles.is_caustics_caster=True
    if o.name.startswith('LOOKx'):o.cycles.is_caustics_receiver=True

c=cam.data
for f in [*range(SAL+37,N+1,6),N]:
    S.frame_set(f);u=fx.smooth((f-SAL-36)/18);iv=cam.matrix_world.inverted();a=-(iv@gc).z;b=-(iv@V((2.37,4.86,.78))).z
    m=2*a*b/(a+b);c.dof.focus_distance=c.dof.focus_distance*(1-u)+m*u;c.dof.aperture_fstop=c.dof.aperture_fstop*(1-u)+18*u
    for k in('focus_distance','aperture_fstop'):c.dof.keyframe_insert(k,frame=f)
S.frame_set(1)
T.finish(cam)
