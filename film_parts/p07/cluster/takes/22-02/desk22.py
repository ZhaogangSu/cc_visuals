"""render script"""
import bpy,math,random,numpy as np,s22 as K
from mathutils import Vector as V,Matrix,noise as N
D=bpy.data;S=bpy.context.scene;R=random.Random(22021);TC=V((-2.62,-1.46));TZ=.7502
def up(): bpy.context.view_layer.update()
def box(o):
    """render script"""
    A=[];
    for q in [o,*o.children_recursive]:
        if q.type!='MESH' or q.hide_render or not len(q.data.vertices): continue
        a=np.empty(len(q.data.vertices)*3,'f');q.data.vertices.foreach_get('co',a);m=np.array(q.matrix_world);a=a.reshape(-1,3)@m[:3,:3].T+m[:3,3];A+=[a.min(0),a.max(0)]
    A=np.array(A);return V(A.min(0)),V(A.max(0))
def move(name,dx,dy,rot=0,dz=0,lean=0):
    """render script"""
    o=D.objects.get(name)
    if not o: print('## 没有',name);return
    a,b=box(o);c=(a+b)/2;M=o.matrix_world.copy();o.parent=None;t=V((TC.x+dx,TC.y+dy,0));P=V((c.x,c.y,0));o.matrix_world=Matrix.Translation(t)@Matrix.Rotation(math.radians(rot),4,'Z')@Matrix.Rotation(lean,4,'X')@Matrix.Translation(-P)@M;up()
    a,_=box(o);o.matrix_world=Matrix.Translation((0,0,TZ+dz-a.z))@o.matrix_world;up();return o
KIT=K.kit('table','bucket');KIT['bucket'].location+=V((.10,-.11,0));up()
MESS=K.prop('table_mess',(2.30,-.55,0),17,replace=('TABLE',));up()
for n in('pr_ice','d22_发圈','pr_saucer.001','pr_spoon.001','pr_saucer.002'):
    if D.objects.get(n): D.objects[n].hide_render=True
for n in('榻靠枕','pr_ice_bucket'):
    if D.objects.get(n): K.off(n)

CUPS=[('pr_coffee',.27,-.27,25),('pr_cup.009',.305,-.095,-50),('pr_coffee.006',.315,.085,70),('pr_cup.011',.105,-.365,140),('pr_cup.013',.125,-.185,-15),('pr_cup.003',.160,-.020,95),('pr_cup.005',.165,.205,200)]
LEV=dict(zip(('pr_cup.002','pr_cup.010','pr_cup.008','pr_cup.012','pr_cup.014','pr_cup.004','pr_cup.006'),(.0475,.0400,.0535,.0445,.0500,.0425,.0560)))
for q in CUPS: move(*q)
for n,lv in LEV.items():
    o=D.objects.get(n)
    for sl in (o.material_slots if o else ()):
        if not(sl.material and 'cupin' in sl.material.name): continue
        m=sl.material.copy();sl.link='OBJECT';sl.material=m
        for q in m.node_tree.nodes:
            if q.type=='MATH' and q.operation=='SUBTRACT' and not q.inputs[1].is_linked:
                if abs(q.inputs[1].default_value-.0415)<1e-4: q.inputs[1].default_value=lv
                elif abs(q.inputs[1].default_value-.026)<1e-4: q.inputs[1].default_value=lv*.55
move('pr_club',-.020,.130,190)

if D.objects.get('ph_碟'):
    for n in('ph_可颂','ph_可颂头','d22_酥皮屑'):
        o=D.objects.get(n)
        if o: M=o.matrix_world.copy();o.parent=D.objects['ph_碟'];o.matrix_world=M
    up();move('ph_碟',-.170,-.270,-30)
for q in(('ph_糖罐',-.205,-.055,120),('ph_糖罐盖',-.045,-.115,40),('ph_眼镜',.165,.355,60),('pr_flute.002',-.105,.370,0),('ph_橡皮',.385,-.020,30),('ph_断铅笔a',.400,.045,95),('ph_断铅笔b',.360,.185,20),('ph_铅笔短',-.022,-.052,-35),
         ('d22_糖包',.375,-.185,20),('d22_糖包.001',.225,.110,80),('d22_糖包.002',.215,-.115,-30),('d22_糖包.003',.045,-.215,10),('d22_糖包.004',.180,-.300,120),('d22_糖包.006',.280,.180,200),('d22_软木塞',.235,.020,70),('d22_桌上纸团',-.315,-.190,0),('ph_柠檬半',.020,.350,0),('d22_瓶口箔',.330,.245,30),('ph_便签纸',.070,-.060,15)): move(*q)

b=D.objects.get('pr_champagne.001')
if b: move('pr_champagne.001',-.360,-.010,95)
def mesh(n,vs,fs,m,smooth=False):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs);me.materials.append(m)
    if smooth: me.shade_smooth()
    o=D.objects.new(n,me);S.collection.objects.link(o);return o
sug=K.mat('sugar_grain',(.93,.93,.92),.10);q=sug.node_tree.nodes['Principled BSDF'];q.inputs['Transmission Weight'].default_value=.6;q.inputs['IOR'].default_value=1.54
vs=[];fs=[]
for dx,dy,sp,n in((.385,-.150,.022,800),(.235,.095,.016,420),(.200,-.130,.018,380),(.33,-.03,.06,260)):
    for i in range(n):
        d=abs(R.gauss(0,1))**1.35*sp;a=R.uniform(0,6.283);x,y=TC.x+dx+d*math.cos(a),TC.y+dy+d*math.sin(a)*.6
        if (x-TC.x)**2+(y-TC.y)**2>.462**2: continue
        s=R.uniform(.00020,.00042);e=Matrix.Rotation(R.uniform(0,6),3,V((R.random(),R.random(),R.random()+.01)).normalized());b0=len(vs);z=TZ+s*1.1+(R.random()*.0014 if d<sp*.35 else 0)
        vs+=[V((x,y,z))+e@V((u*s,v*s*.8,w*s*1.2)) for u in(-1,1) for v in(-1,1) for w in(-1,1)];fs+=[tuple(b0+k for k in f) for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
mesh('SUGAR',vs,fs,sug)
crm=K.mat('bread_crumb',(.50,.27,.10),.85);vs=[];fs=[]
for dx,dy,sp,n in((-.05,.0,.11,170),(-.2,-.2,.08,120),(.25,.0,.12,90)):
    for i in range(n):
        x,y=TC.x+dx+R.gauss(0,sp),TC.y+dy+R.gauss(0,sp)
        if (x-TC.x)**2+(y-TC.y)**2>.46**2: continue
        s=R.uniform(.0003,.0016)*(1.6 if R.random()<.06 else 1);b0=len(vs);vs+=[V((x,y,TZ+s*.5))+V((u*R.uniform(.5,1.3),v*R.uniform(.5,1.3),w*.6))*s for u,v,w in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];fs+=[(b0+u,b0+v,b0+w) for u,v,w in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
mesh('CRUMBS',vs,fs,crm)

def stain():
    m=K.mat('coffee_ring',(.10,.040,.012),.35);nt=m.node_tree;n=nt.nodes;p=n['Principled BSDF'];a=n.new('ShaderNodeAttribute');a.attribute_name='a';nt.links.new(a.outputs['Fac'],p.inputs['Alpha']);return m
sm=stain()
for dx,dy,r0,sd in((.245,-.180,.0275,3),(.395,.110,.0270,8),(.050,-.150,.0280,12)):
    vs=[];al=[];fs=[];n=160;prof=((.80,0),(.90,.05),(.965,.10),(.99,.55),(1.01,.62),(1.03,.12),(1.05,0))
    for i in range(n):
        t=2*math.pi*i/n;k=clip=max(0,min(1,.62+1.5*N.noise(V((math.cos(t)*1.4,math.sin(t)*1.4,sd)))))
        for f,q in prof: rr=r0*f*(1+.012*N.noise(V((math.cos(t)*3,math.sin(t)*3,sd+5))));vs.append((TC.x+dx+rr*math.cos(t),TC.y+dy+rr*math.sin(t),TZ+.00012));al.append(q*k)
    w=len(prof)
    for i in range(n):
        for j in range(w-1): a_,b_=i*w+j,((i+1)%n)*w+j;fs.append((a_,a_+1,b_+1,b_))
    o=mesh('COFFEE_RING',vs,fs,sm,True);o.data.attributes.new('a','FLOAT','POINT').data.foreach_set('value',al);o.visible_shadow=False
def cup(i):
    a,b=box(D.objects[CUPS[i][0]]);return V(((a.x+b.x)/2,(a.y+b.y)/2,b.z-.02))
def where(n): a,b=box(D.objects[n]);return (a+b)/2
def shadow_off(f):
    """render script"""
    for o in S.objects:
        if o.type=='MESH' and (V(o.matrix_world.translation).xy-TC).length<1.0 and .0<=o.matrix_world.translation.z<1.3 and not o.name.startswith(('窗','玻璃','地','毯','西墙')):
            yield o

def runs():
    for i,(n,*_) in enumerate(CUPS):
        root=D.objects.get(n);o=next((q for q in ([root,*root.children_recursive] if root else ()) if q.type=='MESH' and q.name in LEV),None)
        if not o: continue
        sl=next((q for q in o.material_slots if q.material and q.material.name.startswith('pr_porcelain')),None)
        if not sl: continue
        m=sl.material.copy();m.name='cup_run_%d'%i;sl.link='OBJECT';sl.material=m;nt=m.node_tree;N_=nt.nodes;L=nt.links;bs=next(q for q in N_ if q.type=='BSDF_PRINCIPLED')
        def M(op,a,b=None):
            q=N_.new('ShaderNodeMath');q.operation=op
            for k,x in enumerate((a,b)):
                if x is None: continue
                if isinstance(x,(int,float)): q.inputs[k].default_value=x
                else: L.new(x,q.inputs[k])
            return q.outputs[0]
        def ramp(x,a,b): q=N_.new('ShaderNodeMapRange');L.new(x,q.inputs[0]);q.inputs[1].default_value=a;q.inputs[2].default_value=b;q.interpolation_type='SMOOTHSTEP';return q.outputs[0]
        tc=N_.new('ShaderNodeTexCoord');sp=N_.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);nn=N_.new('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=150;nn.inputs['Detail'].default_value=4;L.new(tc.outputs['Object'],nn.inputs['Vector']);nz=M('SUBTRACT',nn.outputs[0],.5)
        top=max(v.co.z for v in o.data.vertices);tot=None
        for k in range((1,2,1,2,1,1,2)[i]):
            a=math.radians((-28,34,8,-46,22,-12,40)[i]+k*31);d_=(o.matrix_world.inverted().to_3x3()@V((math.cos(a),math.sin(a),0)));d_.z=0;d_.normalize()
            px=M('ADD',M('MULTIPLY',sp.outputs[0],d_.x),M('MULTIPLY',sp.outputs[1],d_.y));py=M('ADD',M('ADD',M('MULTIPLY',sp.outputs[0],-d_.y),M('MULTIPLY',sp.outputs[1],d_.x)),M('MULTIPLY',nz,.0022));ab=M('ABSOLUTE',py);le=(.026,.014,.034,.020,.011,.030,.018)[i]*(1 if k==0 else .5)
            z=sp.outputs[2];in_=M('MULTIPLY',ramp(px,.004,.010),ramp(M('ADD',z,M('MULTIPLY',nz,.002)),top-le-.0008,top-le));edge=M('MULTIPLY',ramp(ab,.0018,.0013),M('ADD',.42,M('MULTIPLY',ramp(ab,.0007,.0013),.45)))
            rim=M('MULTIPLY',M('MULTIPLY',ramp(z,top-.0034,top-.0012),ramp(ab,.013,.007)),M('MULTIPLY',ramp(nn.outputs[0],.44,.60),.55));q=M('MAXIMUM',M('MULTIPLY',in_,edge),M('MULTIPLY',rim,ramp(px,.004,.010)));tot=q if tot is None else M('MAXIMUM',tot,q)
        mx=N_.new('ShaderNodeMix');mx.data_type='RGBA';l=next((l for l in L if l.to_node==bs and l.to_socket.name=='Base Color'),None);L.new(tot,mx.inputs[0])
        if l: L.new(l.from_socket,mx.inputs[6])
        else: mx.inputs[6].default_value=bs.inputs['Base Color'].default_value
        mx.inputs[7].default_value=(.13,.052,.017,1);L.new(mx.outputs[2],bs.inputs['Base Color'])
runs()
for m in D.materials:
    if not m.node_tree: continue
    if 'toast' in m.name:
        for q in m.node_tree.nodes:
            if q.type=='MIX' and q.blend_type=='MULTIPLY' and not q.inputs[7].is_linked: q.inputs[7].default_value=(1,.90,.72,1) if 'cut' in m.name else (.95,.66,.38,1)
    if m.name.startswith('pr_bottle'):
        k=.42 if '_in' in m.name else .20
        for q in m.node_tree.nodes:
            c=q.inputs.get('Base Color') if q.type=='BSDF_PRINCIPLED' else q.inputs.get('Color') if q.type=='BSDF_TRANSPARENT' else None
            if c and not c.is_linked: v=c.default_value;c.default_value=(v[0]*k,v[1]*k*.92,v[2]*k,1)
