
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
from mathutils import noise as MN
start(1200,lid=1.0,mattress=False,velvet=False,board=False);hide(list(D.collections['运鱼推车'].all_objects))
W=7.2;X=.8;PI=math.pi;S=sc();AX=-1.5

BANK=[(-96,-36,35.3,.035),(-36,-12,34.7,.05),(-12,3,29.6,.10),(3,10,13.3,.20),(10,16,17.2,.46),(16,22,21.5,.62),(22,30,27.1,.72),(30,48,34.0,.80)]
SIDE=[.10,.20,.72,1.15,.35]
def skey(sock,t,v): sock.default_value=v;sock.keyframe_insert('default_value',frame=F(t))
def bankkeys(b):
    s,l=b[2],b[3]
    return [(0,.004),(s-.04,.004),(s,.8*l),(s+.07,.06*l),(s+.2,.08*l),(s+.27,.9*l),(s+.36,.3*l),(s+.5,.85*l),(s+3,l)]+([(33.8,l),(36,l*(1.3 if b[0]>8 else .6))] if s+3<33.8 else [(max(s+3.1,37.5),l*(1.3 if b[0]>8 else 1))])
KEYS=[bankkeys(b) for b in BANK]
for i in range(5):
    o=ob(f'顶灯_{i}');l=o.data;full=l.energy
    for j,(a,b,_,_) in enumerate(BANK):
        d=l.copy();d.animation_data_clear();n=link(D.objects.new(f'bank{i}_{j}',d));n.matrix_world=o.matrix_world.copy();n.location.y=(a+b)/2;d.size_y=b-a-.3
        for t,v in KEYS[j]: key(d,'energy',F(t),full*(b-a)/143*v*SIDE[i])
    o.hide_render=True
def scale_strength(m,make):
    t=m.node_tree;e=next(n for n in t.nodes if n.type=='EMISSION');s=e.inputs['Strength'];src=s.links[0].from_socket if s.is_linked else None;f=t.nodes.new('ShaderNodeMath');f.operation='MULTIPLY'
    if src: t.links.new(src,f.inputs[0])
    else: f.inputs[0].default_value=s.default_value
    make(t,f.inputs[1]);t.links.new(f.outputs[0],s)
def by_bank(t,sock):
    N,L=t.nodes.new,t.links.new;geo=N('ShaderNodeNewGeometry');sp=N('ShaderNodeSeparateXYZ');L(geo.outputs['Position'],sp.inputs[0]);prev=None
    for j,(a,b,_,_) in enumerate(BANK):
        c=N('ShaderNodeMath');c.operation='COMPARE';L(sp.outputs['Y'],c.inputs[0]);c.inputs[1].default_value=(a+b)/2;c.inputs[2].default_value=(b-a)/2;m=N('ShaderNodeMath');m.operation='MULTIPLY_ADD';L(c.outputs[0],m.inputs[0])
        for tt,v in KEYS[j]: skey(m.inputs[1],tt,v)
        if prev: L(prev.outputs[0],m.inputs[2])
        else: m.inputs[2].default_value=0
        prev=m
    L(prev.outputs[0],sock)
FILL=[(0,.006),(8,.01),(13.2,.03),(15,.07),(21,.13),(27,.20),(33.6,.24),(36.5,.42),(40,.42)]
def by_fill(t,sock):
    for tt,v in FILL: skey(sock,tt,v)
for n in('灯管_冷白','灯管_暖白'): scale_strength(D.materials[n],by_bank)
for n in('灯箱','办公室窗亮','壁灯亮','远窗','红字显示'): scale_strength(D.materials[n],by_fill)
for n in D.worlds['夜'].node_tree.nodes:
    if n.type=='BACKGROUND': by_fill(None,n.inputs['Strength'])
for n in('鱼台暖灯','灵车右暖灯'):
    l=D.objects[n].data;b=l.energy
    for t,v in FILL: key(l,'energy',F(t),b*v)
lamp=area((-2.05,8.0,2.3),(-1.55,7.42,.7),.14,4,(1,.78,.52),'worklamp',spread=75)
for t,v in((0,.6),(3,1.2),(8,2.6),(13.4,5),(24,5),(34,1.6),(37,1.0)): key(lamp.data,'energy',F(t),v)

show_phone();p=ob('PHONE_ROOT');TILT=math.radians(-72)
p.rotation_euler=(Matrix.Rotation(TILT,4,'X')@Matrix.Rotation(PI+math.radians(2.5),4,'Z')).to_euler();p.location=(AX,7.392,.742)
for t,v in((0,1.5),(8,2.0),(20,3),(30,4),(40,5)): screen(1,v,F(t))
glow=area((AX,7.43,.75),(AX,7.9,.50),.07,.05,(.42,.62,1),'phoneglow',spread=150);glow.visible_camera=False
for t,v in((0,.05),(8,.12),(20,.9),(28,2),(34,4),(40,6)): key(glow.data,'energy',F(t),v)

def her(zh,i0,i1,at=X): return say('xiuyun_call',at,zh,'',(AX,7.4,.8),i0=i0,i1=i1,size=.02)
h0=her('建平？！建平！',0,4);T.name_card('林秀云',h0.f0,F(4.8),above=h0)
her('是不是你？你说话！',4,11,1.25);her('你跑到哪里去了？',11,18,1.80)
for zh,a,b,sh in(('秀云，是舅舅。',0,5,0),('我找到他了。',5,10,0),('他没有跑。',10,14,0),('你告诉我姐姐，',14,20,-.15),('你告诉街上所有的人，',20,29,0),('建平没有跑，',29,34,0),('他没有拿钱，一分钱都没有拿。',34,46,0),('他是给人家害了。',46,53,0),('他是好孩子。',53,58,0),('舅舅带他回家。',58,64,0)):
    say('weng_call',W+sh,zh,'',(AX,8,1),i0=a,i1=b,size=.1)

_C={}
def inst(src,loc,rz=0,tilt=(0,0,0),parent=None,sit=True):
    """render script"""
    s=ob(src);K_=(src,tuple(tilt))
    if K_ not in _C:
        q=Euler(tilt).to_matrix().to_4x4()@s.matrix_world.to_3x3().to_4x4();b=[q@Vector(k) for k in s.bound_box];lo=[min(v[i] for v in b) for i in range(3)];hi=[max(v[i] for v in b) for i in range(3)];_C[K_]=(q,Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2])),hi[2]-lo[2])
    q,c,h=_C[K_];o=link(D.objects.new('S17_'+src,s.data),'S17_PROPS');M=Matrix.Translation(Vector(loc))@Matrix.Rotation(rz,4,'Z')@Matrix.Translation(-c)@q
    for a,b in zip(o.material_slots,s.material_slots):
        if b.link=='OBJECT': a.link='OBJECT';a.material=b.material
    if parent: o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    o.matrix_world=M;return o
def find(prefix,big=False):
    c=[o for o in D.objects if o.name.startswith(prefix) and o.type=='MESH' and not o.name.startswith('S17')];assert c,prefix
    return c[0].name
CUP=find('蓝白咖啡杯');HOOK=find('铁钩');GLOVE=find('garden_gloves_01');TRUCK=find('hand_truck');SCALE=find('挂秤');HOSE=find('garden_hose');PAL=find('托盘')
FOAMB=[find('泡沫箱%d'%k) for k in(2,5,0,7,4,1,6)];CART_=[find('黄纸箱%d'%k) for k in(1,5,7,3,0,2,4,6)];WAX=[find('蜡纸箱白%d'%k) for k in(2,7,5,4,3)];TOTE=[find('空箱摞0')]

cloth=D.materials.new('S17_cloth');t=cloth.node_tree;P=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');N,L=t.nodes.new,t.links.new
oi=N('ShaderNodeObjectInfo');tc=N('ShaderNodeTexCoord');n1=N('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=16;n1.inputs['Detail'].default_value=5;n2=N('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=260;n2.inputs['Detail'].default_value=2
L(tc.outputs['Object'],n1.inputs['Vector']);L(tc.outputs['Object'],n2.inputs['Vector']);mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.65;mr.inputs[3].default_value=.35;mr.inputs[4].default_value=1.15;L(n1.outputs[0],mr.inputs[0])
mx=N('ShaderNodeVectorMath');mx.operation='SCALE';L(oi.outputs['Color'],mx.inputs[0]);L(mr.outputs[0],mx.inputs['Scale']);L(mx.outputs[0],P.inputs['Base Color'])
rr=N('ShaderNodeMapRange');rr.inputs[1].default_value=.35;rr.inputs[2].default_value=.65;rr.inputs[3].default_value=.38;rr.inputs[4].default_value=.95;L(n1.outputs[0],rr.inputs[0]);L(rr.outputs[0],P.inputs['Roughness'])
bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.003;L(n2.outputs[0],bp.inputs['Height']);L(bp.outputs[0],P.inputs['Normal'])
def hatmesh(kind,seed):
    """render script"""
    V=[];Fc=[];na=168;off=Vector((seed*7.3,seed*3.1,kind*5));rr_=random.Random(seed*10+kind);lean=rr_.uniform(0,6.28)
    rx,ry=((.112,.134),(.098,.110),(.088,.102))[kind]
    PF=(((.93,0),(.955,.010),(1.08,.018),(1.125,.026),(1.11,.034),(1.0,.043),(.85,.050),(.65,.056),(.45,.060),(.25,.062),(.11,.063),(.0,.063)),
        ((.99,.002),(1.075,.001),(1.105,.010),(1.11,.028),(1.10,.044),(1.06,.052),(1.0,.050),(.985,.056),(1.02,.068),(1.0,.084),(.92,.099),(.77,.111),(.57,.119),(.36,.122),(.18,.121),(.07,.119),(0,.118)),
        ((1,0),(1.015,.012),(1.02,.028),(1.0,.048),(.95,.070),(.87,.088),(.74,.103),(.57,.114),(.38,.121),(.2,.124),(.09,.125),(0,.125)))[kind]
    nu=len(PF)-1;grooves=(8,0,6)[kind]
    for i,(R,z0) in enumerate(PF):
        for j in range(na):
            a=j*2*PI/na;c,s=math.cos(a),math.sin(a);r=R;z=z0;u=i/nu
            if kind==0: z*=1-.40*max(0,s)*R+.12*max(0,-s);r*=1+.05*max(0,-s)*(i>1)
            if kind==1:
                r*=1+(.026 if i<6 else .018)*math.cos(a*28)*(i>0);z*=1-.30*max(0,math.cos(a-lean))*max(0,(i-6)/nu)*1.6*(R**.5)
            if grooves and 1<i<nu:
                g=((a/(2*PI)*grooves+.5)%1-.5)/grooves*2*PI;e=math.exp(-(g*max(R,.15)/.045)**2);r*=1-.012*e;z-=.0022*e
            q=Vector((rx*r*c,ry*r*s,z));am=(.007,.012,.006)[kind]*min(1,z0/.05);k=MN.noise(q*13+off);k2=MN.noise(q*31+off);w=(.5-abs(MN.noise(q*22+off*2)))*2
            q.z=max(0,q.z+am*(k*1.4+.5*k2)-am*.35*max(0,w-.55)*2);q.x+=am*k2*.8;q.y+=am*k*.6
            if kind==1: q.x+=.022*u*u*math.cos(lean);q.y+=.022*u*u*math.sin(lean)
            V.append(q)
    for i in range(nu):
        for j in range(na): Fc.append((i*na+j,i*na+(j+1)%na,(i+1)*na+(j+1)%na,(i+1)*na+j))
    if kind!=1:
        half,out={0:(1.05,.058),2:(1.0,.076)}[kind];m=26;b0=len(V)
        for lay in(0,1):
            for i in range(6):
                for j in range(m+1):
                    e=(j/m*2-1);a=PI/2+e*half;w=out*(1-abs(e)**2.6)*i/5-.012*(i==0);c,s=math.cos(a),math.sin(a)
                    x=(rx+w*.55)*c;y=(ry+w)*s;z={0:.014-.10*w,2:.026-.12*w-2.2*x*x}[kind];V.append(Vector((x,y,max(.001,z)+lay*.0035+.0016*MN.noise(Vector((x*30,y*30,seed))))))
        n6=6*(m+1)
        for i in range(5):
            for j in range(m):
                q=b0+i*(m+1)+j;Fc.append((q,q+1,q+m+2,q+m+1));Fc.append((q+n6,q+n6+m+1,q+n6+m+2,q+n6+1))
        for j in range(m): q=b0+5*(m+1)+j;Fc.append((q,q+1,q+1+n6,q+n6))
    if kind!=1:
        c0=len(V);top=V[nu*na]
        for k in range(8): V.append(top+Vector((.008*math.cos(k*PI/4),.008*math.sin(k*PI/4),.000)))
        V.append(top+Vector((0,0,.005)));Fc+=[(c0+k,c0+(k+1)%8,c0+8) for k in range(8)]
    me=D.meshes.new(f'hat{kind}_{seed}');me.from_pydata(V,[],Fc);me.materials.append(cloth);me.shade_smooth();return me
HM={k:[hatmesh(k,s) for s in(1,2,3)] for k in(0,1,2)}
COL={0:[(.11,.085,.06),(.13,.125,.12),(.06,.068,.085),(.19,.14,.085)],1:[(.035,.037,.045),(.025,.05,.13),(.05,.085,.05),(.30,.075,.02),(.19,.19,.18),(.22,.03,.025)],2:[(.03,.055,.15),(.24,.20,.13),(.04,.04,.042),(.28,.035,.028),(.12,.14,.10)]}
HR=random.Random(41);HATS=[];DECK={0:[],1:[],2:[]}
def colour(k):
    if not DECK[k]: DECK[k]=COL[k][:];HR.shuffle(DECK[k])
    return DECK[k].pop()
def hat(x,y,z,rz=None,kind=None,seed=None,flip=None,parent=None):
    kind=HR.choice([0,1,1,2,2,0,1]) if kind is None else kind;o=link(D.objects.new('HAT',HM[kind][HR.randrange(3)]),'S17_HATS');s=HR.uniform(.97,1.10);o.scale=(s,s,s);o.color=(*[c*HR.uniform(.8,1.25) for c in colour(kind)],1)
    rz=HR.uniform(0,6.28) if rz is None else rz;o.location=(x,y,z+.002);o.rotation_euler=(HR.uniform(-.05,.05),HR.uniform(-.05,.05),rz)
    if parent: o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
    HATS.append(o);return o

def smoke(name,sx,sz,speed,dens):
    m=D.materials.new(name);t=m.node_tree;t.nodes.clear();N,L=t.nodes.new,t.links.new;g=N('ShaderNodeTexCoord');oi=N('ShaderNodeObjectInfo');mp=N('ShaderNodeMapping');L(g.outputs['Object'],mp.inputs[0]);mp.inputs['Scale'].default_value=(sx,sx,sz)
    skey_=mp.inputs['Location'];skey_.default_value=(0,0,0);skey_.keyframe_insert('default_value',frame=1);skey_.default_value=(0,0,-speed*40);skey_.keyframe_insert('default_value',frame=1200)
    for fc in curves(t):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    ns=N('ShaderNodeTexNoise');ns.noise_dimensions='4D';ns.inputs['Detail'].default_value=3;ns.inputs['Distortion'].default_value=1.2;L(mp.outputs[0],ns.inputs['Vector']);w=N('ShaderNodeMath');w.operation='MULTIPLY';w.inputs[1].default_value=50;L(oi.outputs['Random'],w.inputs[0]);L(w.outputs[0],ns.inputs['W'])
    r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=.46;r.inputs[2].default_value=.72;L(ns.outputs[0],r.inputs[0])
    uv=N('ShaderNodeSeparateXYZ');L(g.outputs['UV'],uv.inputs[0])
    gr=N('ShaderNodeTexGradient');gr.gradient_type='SPHERICAL';mp2=N('ShaderNodeMapping');mp2.inputs['Location'].default_value=(-1,-1,0);mp2.inputs['Scale'].default_value=(2,2,0);L(g.outputs['UV'],mp2.inputs[0]);L(mp2.outputs[0],gr.inputs[0])
    a=N('ShaderNodeMath');a.operation='MULTIPLY';L(r.outputs[0],a.inputs[0]);L(gr.outputs[1],a.inputs[1]);b=N('ShaderNodeMath');b.operation='MULTIPLY';L(a.outputs[0],b.inputs[0]);L(oi.outputs['Alpha'],b.inputs[1]);c=N('ShaderNodeMath');c.operation='MULTIPLY';c.use_clamp=True;c.inputs[1].default_value=dens;L(b.outputs[0],c.inputs[0])
    tr=N('ShaderNodeBsdfTransparent');tl=N('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.9,.92,.95,1);df=N('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.9,.92,.95,1);ad=N('ShaderNodeMixShader');L(tl.outputs[0],ad.inputs[1]);L(df.outputs[0],ad.inputs[2]);mx=N('ShaderNodeMixShader');u=N('ShaderNodeOutputMaterial');L(c.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(ad.outputs[0],mx.inputs[2]);L(mx.outputs[0],u.inputs[0])
    return m
def card(name,w,h,m):
    me=D.meshes.new(name);me.from_pydata([(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[],[(0,1,2,3)]);uv=me.uv_layers.new()
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
    me.materials.append(m);return me
STEAM=card('steam',.15,.36,smoke('S17_steam',9,5,.11,1.5));PUFF=card('puff',.7,.5,smoke('S17_breath',3.2,3.6,.12,.9))
def steam(x,y,z,s=1):
    o=link(D.objects.new('STEAM',STEAM),'S17_PROPS');o.location=(x,y,z-.05*s);o.scale=(s,s,s);o.visible_shadow=False;return o
def cup(x,y,z,hot=True):
    inst(CUP,(x,y,z),HR.uniform(0,6));
    if hot: steam(x,y+.01,z+.10,HR.uniform(.8,1.15))
def breath(x,y,z,t0,dx):
    o=link(D.objects.new('BREATH',PUFF),'S17_PROPS');o.visible_shadow=False
    for t,q,a,s in((t0,0,0,.35),(t0+.7,.5,1,.75),(t0+2.6,1,0,1.4)):
        key(o,'location',F(t),(x+dx*q,y,z+.10*q));key(o,'scale',F(t),(s,s,s));key(o,'color',F(t),(1,1,1,a))

PR=random.Random(9)
def stack(x,y,deg,cols,kind='foam',pallet=False):
    """render script"""
    a=math.radians(deg);ux=Vector((math.cos(a),math.sin(a),0));src,w,h={'foam':(FOAMB,.69,.331),'carton':(CART_,None,None),'wax':(WAX,None,None),'tote':(TOTE,None,None)}[kind]
    inst(src[0],(0,0,-50));q=_C[(src[0],(0,0,0))]
    if w is None:
        b=[q[0]@Vector(k) for k in ob(src[0]).bound_box];w=max(v.x for v in b)-min(v.x for v in b)+.015;h=q[2]*(.995)
    half=w*len(cols)/2;dx=x-AX;inner=abs(dx)-half;x=AX+math.copysign(half+.50+max(0,inner-.6)*.42,dx)
    z0=0;out=[]
    if pallet: inst(PAL,(x,y,0),a);z0=.143
    for i,k in enumerate(cols):
        c=Vector((x,y,0))+ux*(i-(len(cols)-1)/2)*w
        for j in range(k):
            inst(PR.choice(src),(c.x+PR.uniform(-.012,.012),c.y+PR.uniform(-.014,.014),z0+j*h),a+PR.uniform(-.035,.035)+(PI if PR.random()<.5 else 0))
        out.append((c.x,c.y,z0+k*h))
    return out
def on(tp,dx=0,dy=0): return (tp[0]+dx,tp[1]+dy,tp[2])

GREY=find('鱼箱_灰');BLUE=find('鱼箱_蓝')
def pile(tp,n,kinds=None,w=.30,d=.20):
    """render script"""
    done=[]
    for i in range(n):
        for _ in range(60):
            dx,dy=HR.uniform(-w,w),HR.uniform(-d,d)
            if all((dx-q[0])**2+(dy-q[1])**2>.215**2 for q in done): break
        near=min([math.hypot(dx-q[0],dy-q[1]) for q in done] or [9]);o=hat(tp[0]+dx,tp[1]+dy,tp[2]+(.045 if near<.215 else 0),kind=kinds[i%len(kinds)] if kinds else None)
        if near<.215: o.rotation_euler.x+=HR.choice((-.38,.38));o.rotation_euler.y+=HR.uniform(-.25,.25)
        done.append((dx,dy))
        last=o
    return last
a=stack(-2.95,9.0,-14,[1,2],'wax');pile(a[1],1,[0],.05,.05);inst(GLOVE,on(a[0],.05,.04),.6)
b_=stack(-.35,8.75,12,[1],'wax')
cup(-.10,9.22,.0);hat(*on(b_[0],.02,.03),rz=2.7,kind=1).color=(.022,.022,.028,1)
a=stack(-.15,10.9,19,[2,1],'carton');pile(a[0],2,[1,0],.14,.10);pile(a[1],2,[2,1],.14,.10)
a=stack(-3.05,11.7,-21,[2,2]);pile(a[0],3,[2,0,1]);pile(a[1],2,[1,0]);inst(HOOK,on(a[1],.22,.16),.5,(PI/2,0,0))
inst(GREY,(.75,12.6,0),.4);inst(GREY,(.72,12.63,.30),.47);pile((.72,12.63,.62),2,[1,2],.2,.12)
a=stack(-2.75,13.9,-9,[2],'wax');inst(BLUE,(-3.5,14.2,0),-.3);cup(*on(a[0],-.1,.08));cup(*on(a[0],.12,.02));cup(*on(a[0],.0,-.10))
a=stack(-.10,14.5,15,[2,3],'foam');pile(a[0],3,[0,1,2]);pile(a[1],2,[1,2])
a=stack(-3.45,16.1,-24,[3,2],'carton',True);pile(a[1],2,[2,1],.15,.1);pile(a[0],2,[0,1],.15,.1);inst(TRUCK,(-2.52,16.55,.0),PI*.5+.3)
a=stack(-2.70,17.7,-12,[2],'foam');pile(a[0],4,[1,0,2,1])
a=stack(-3.65,18.3,-3,[3]);inst(GLOVE,on(a[0],0,.02),.2);inst(GLOVE,on(a[0],.03,.0),1.5).location.z+=.035
a=stack(-.52,17.9,21,[2],'carton');pile(a[0],2,[0,2],.14,.1)
a=stack(-2.95,20.3,-17,[1,2],'foam');pile(a[1],3,[2,1,0]);pile(a[0],3,[1,0,1])
inst(GREY,(-.12,20.5,0),-.35);inst(GREY,(-.13,20.52,.30),-.28);inst(GREY,(-.11,20.5,.60),-.42);pile((-.11,20.5,.92),2,[1,0],.2,.1)
LASTX,LASTY=-2.62,22.75
a=stack(LASTX,LASTY,-13,[4],'foam');BRIM=hat(*on(a[0],.16,.09),rz=PI*.5*-1+1.1,kind=0);hat(*on(a[0],-.15,-.03),kind=1)
a=stack(-.05,23.3,17,[2],'foam');pile(a[0],2,[2,1]);cup(*on(a[0],.27,-.1))

upd();dg=bpy.context.evaluated_depsgraph_get()
def top(x,y,z=2.3):
    h,l,n,_,o,_=S.ray_cast(dg,Vector((x,y,z)),Vector((0,0,-1)));return (l,n,o) if h and not o.hide_render else None
QR=random.Random(23);found=0;got=[]
for _ in range(6000):
    if found>=75: break
    x=QR.choice((-1,1))*QR.uniform(4.3,7.2);y=QR.uniform(1,29);c=top(x,y)
    if not c or not .22<c[0].z<1.7 or c[1].z<.96 or any((x-g[0])**2+(y-g[1])**2<.35**2 for g in got): continue
    ring=[top(x+.1*math.cos(k),y+.1*math.sin(k)) for k in(0,1.05,2.1,3.14,4.2,5.2)]
    if any(r is None or abs(r[0].z-c[0].z)> .022 for r in ring): continue
    k=QR.random();got.append((x,y));found+=1
    if k<.84: hat(x,y,c[0].z)
    elif k<.92: cup(x,y,c[0].z)
    else: inst(GLOVE,(x,y,c[0].z),QR.uniform(0,6))
print('#scatter',found,'hats',len(HATS))

for x,y,am,per,ph in((-3.05,15.0,.020,4.7,0),(.30,12.1,.026,4.7,1.7)):
    e=D.objects.new('swing',None);link(e);e.location=(x,y,6.6);upd();s=inst(SCALE,(x,y,_C[(SCALE,(0,0,0))][2]*-1+6.6) if (SCALE,(0,0,0)) in _C else (x,y,1.02),0,parent=e);upd()
    bb=[s.matrix_world@Vector(k) for k in s.bound_box];zlo=min(v.z for v in bb)
    for f in range(1,1200,9):
        tt=(f-1)/30;q=am*math.exp(-tt/13);e.rotation_euler=(q*.35*math.sin(tt*2*PI/per+ph+1),q*math.sin(tt*2*PI/per+ph),.05*q*20*math.sin(tt*.9));e.keyframe_insert('rotation_euler',frame=f)
    e.rotation_euler=(0,0,0)
    print('#scale',x,y,round(zlo,2),[round(v,2) for v in s.dimensions])

fk=next(o for o in D.objects if o.name.startswith('叉车0') and not o.hide_render);fk.location.x-=2.05;fk.location.y+=.6;upd();dg=bpy.context.evaluated_depsgraph_get()
bb=[fk.matrix_world@Vector(k) for k in fk.bound_box];fx=(min(v.x for v in bb)+max(v.x for v in bb))/2;fy0,fy1=min(v.y for v in bb),max(v.y for v in bb);fy=fy0+(fy1-fy0)*.36
c=top(fx,fy,3.5) or top(fx+.25,fy,3.5);bz=c[0].z if c and c[0].z>1.6 else 2.2;print('#forklift',round(fx,2),round(fy0,2),round(fy1,2),'beacon z',round(bz,2))
OFF=38.3;amb=D.materials.new('S17_amber');t=amb.node_tree;P=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');P.inputs['Base Color'].default_value=(.75,.20,.01,1);P.inputs['Roughness'].default_value=.12;P.inputs['Emission Color'].default_value=(1,.36,.03,1)
for tt,v in((0,2.2),(30,1.8),(OFF-.9,1.4),(OFF-.5,.7),(OFF-.35,1.2),(OFF,.02),(40,.0)): skey(P.inputs['Emission Strength'],tt,v)
V=[];Fc=[];n=20;prof=[(.052,0),(.052,.016),(.045,.018),(.045,.07),(.036,.088),(.016,.097),(.001,.099)]
for r_,z in prof: V+=[(r_*math.cos(k*2*PI/n),r_*math.sin(k*2*PI/n),z) for k in range(n)]
for i in range(len(prof)-1): Fc+=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for k in range(n)]
bc=mesh('BEACON',V,Fc,amb,(fx,fy,bz));bc.visible_shadow=False
turn=D.objects.new('beaconturn',None);link(turn);turn.location=(fx,fy,bz+.05);turn.rotation_mode='XYZ'
for k in(0,1):
    l=spot((0,0,0),(1,0,-.10),62,1,(1,.42,.06),'amber',blend=.9,radius=.03);l.parent=turn;l.rotation_euler=(Vector((math.cos(k*PI),math.sin(k*PI),-.13))).to_track_quat('-Z','Y').to_euler()
    for tt,v in((0,0),(17,0),(22,260),(30,420),(OFF-.9,380),(OFF-.5,120),(OFF-.35,260),(OFF,0),(40,0)): key(l.data,'energy',F(tt),v)
ang=0.4
for f in range(1,1201,4):
    tt=(f-1)/30;turn.rotation_euler=(0,0,ang);turn.keyframe_insert('rotation_euler',frame=f);ang+=(4/30)*(2.6*(1-min(1,tt/OFF))**.8+.35*(tt<OFF))

wat=mat('drop',(.9,.95,1),.02,trans=1)
import bmesh
me=D.meshes.new('drop');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=8,radius=1);bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(wat)
def drip(x,y,z,times,r=.0042,floor=.003,grow=.8):
    """render script"""
    for i,t0 in enumerate(times):
        o=link(D.objects.new('DROP',me),'S17_PROPS');f0=F(t0);fall=max(3,round(math.sqrt(2*(z-floor)/9.8)*30));vis(o,1,False);vis(o,F(t0-grow),True);vis(o,f0+fall,False)
        key(o,'scale',F(t0-grow),(r*.1,)*3);key(o,'scale',f0,(r,r,r*1.35));key(o,'location',1,(x,y,z));key(o,'location',f0,(x,y,z-r))
        for k in range(1,fall+1): key(o,'location',f0+k,(x,y,max(floor,z-r-4.9*(k/30)**2)),interp='LINEAR')
fr=BRIM.matrix_world if False else None
upd();M=BRIM.matrix_world;bt=M@Vector((0,.134+.040,.004))
print('#brim',[round(v,2) for v in bt])
drip(bt.x,bt.y,bt.z,(27.9,31.2,34.9,39.1),r=.0045,floor=.02)

for x,z,t0,dx in((-3.6,1.55,14.6,.4),(.9,1.45,16.0,-.35),(-3.7,1.6,18.4,.45),(1.1,1.5,19.6,-.4),(-3.9,1.5,22.4,.45),(1.2,1.6,24.4,-.4),(-3.8,1.55,26.6,.4),(1.0,1.5,28.0,-.4),(-3.6,1.6,30.4,.45),(.9,1.55,32.0,-.4),(-3.4,1.6,33.6,.4),(.8,1.6,36.3,-.35),(-3.5,1.55,37.6,.35)):
    y={14.6:7.9,16.0:8.6,18.4:10.0,19.6:11,22.4:13.0,24.4:14.6,26.6:16.2,28.0:17,30.4:18,32.0:18.6,33.6:19,36.3:20.4,37.6:21.4}[t0];breath(x,y,z,t0,dx)
motes((AX,8.2,1.2),(1.6,1.6,1.2),40,r=(.0003,.0008),emit=.05)

E_=(AX,7.38,.775);H=lambda y,z=.8:(AX,y,z)
K=[dict(t=0,p=(-1.497,7.500,.780),at=(-1.5,7.38,.775),mm=50,f=11,focus=(AX,7.374,.79)),
 dict(t=1.4,p=(-1.496,7.535,.781),at=(-1.5,7.38,.773),focus=(AX,7.376,.785)),
 dict(t=4,p=(-1.49,7.70,.787),at=(-1.5,7.38,.766),mm=50,f=8,focus=E_),
 dict(t=6.6,p=(-1.485,7.97,.80),at=(-1.5,7.38,.768),f=5,focus=E_),
 dict(t=9.4,p=(-1.47,8.38,.83),at=(-1.5,7.38,.785),mm=48,f=3.5,focus=E_),
 dict(t=11.6,p=(-1.45,8.82,.87),at=(-1.5,7.38,.82),f=3.2,focus=E_),
 dict(t=13.4,p=(-1.43,9.45,.93),at=(-1.5,7.38,.87),mm=45,f=2.8,focus=E_),
 dict(t=16.0,p=(-1.40,11.0,1.02),at=(-1.49,7.4,.90),mm=42,f=2.8,focus=(AX,7.6,.8)),
 dict(t=18.5,p=(-1.38,12.7,1.10),at=(-1.49,7.4,.91),mm=40,f=2.8,focus=(AX,8.9,.8)),
 dict(t=20.7,p=(-1.40,14.5,1.16),at=(-1.49,7.4,.91),f=2.8,focus=(AX,10.8,.8)),
 dict(t=22.8,p=(-1.42,16.6,1.21),at=(-1.48,7.4,.90),f=2.8,focus=(AX,12.6,.8)),
 dict(t=25.6,p=(-1.45,19.0,1.25),at=(-1.47,7.4,.89),mm=41,f=2.8,focus=(AX,14.6,.8)),
 dict(t=28.5,p=(-1.46,20.6,1.26),at=(-1.46,7.4,.88),f=2.8,focus=(AX,16.4,.8)),
 dict(t=31.0,p=(-1.46,21.5,1.26),at=(-1.45,7.4,.87),mm=42,f=2.8,focus=(AX,17.0,.8)),
 dict(t=33.4,p=(-1.46,22.2,1.26),at=(-1.45,7.4,.86),mm=43,f=3.2,focus=(AX,15.0,.8)),
 dict(t=36.0,p=(-1.46,23.6,1.30),at=(-1.45,7.4,.85),mm=44,f=4.5,focus=(AX,7.6,.8)),
 dict(t=40,p=(-1.46,26.2,1.40),at=(-1.45,7.4,.83),mm=46,f=5.6,focus=(AX,7.6,.8))]
camera(K,hand=.9,seed=17)

DR=random.Random(5);V=[];Fc=[]
for _ in range(900):
    x,y=DR.uniform(-1.98,-1.12),DR.uniform(7.36,7.545)
    if abs(x-AX+.02)<.085+.02*math.sin(y*90) and DR.random()<.93: continue
    r_=.0005+.0030*DR.random()**4;h_=r_*DR.uniform(.42,.6);sx=DR.uniform(.85,1.25);b0=len(V)
    for i in range(4):
        q=i/4*PI/2
        for k in range(12): V.append((x+r_*sx*math.cos(q)*math.cos(k*PI/6),y+r_/sx*math.cos(q)*math.sin(k*PI/6),.6612+h_*math.sin(q)))
    V.append((x,y,.6612+h_))
    for i in range(3): Fc+=[(b0+i*12+k,b0+i*12+(k+1)%12,b0+i*12+12+(k+1)%12,b0+i*12+12+k) for k in range(12)]
    Fc+=[(b0+36+k,b0+36+(k+1)%12,b0+48) for k in range(12)]
mesh('water_beads',V,Fc,wat)
import look
look.haze(.006,box=((-9,-30,.0),(6,29,6.0)))
T.finish(sc().camera)
