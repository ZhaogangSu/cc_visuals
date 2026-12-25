"""render script"""
import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'));sys.path.insert(0,os.path.join(ROOT,'cluster/lib'))
import bpy,math,random
from mathutils import Vector
import text3d as T,s26 as H,look
N=420;sc=H.setup(N);D=bpy.data;R=random.Random(2606);O=D.objects
H.hide('外_孩子')
P=lambda n:O[n].matrix_world.translation.copy()
bpy.context.view_layer.update()
SN,PN,PH,TB=P('26_辣条_把手'),P('26_钢笔_把手'),P('26_手机_把手'),P('tablet_screen')
NB=O['26_笔尖'].matrix_world@Vector((-.035,0,.003));LT=PN+Vector((-.07,.02,0))

T.speak('Wilson','你们那时候，第一次见面，希望他跟你们说什么？',"What did y'all want him to say, like, the first time?",start=10,end=118,dur=108)
T.speak('他','让他说一声你好。','Tell him to say hello,',start=125,end=180,dur=55)
T.speak('他','再问问她今天过得怎么样。','and ask her how her day was.',start=185,end=260,dur=75)
T.speak('Wilson','就这样？',"That's it?",start=271,end=307,dur=36)
T.speak('小雨','就这样，去吧，Wilson。',"That's it. Go, Wilson.",start=310,end=355,dur=45)
T.speak('小雨','我们在地图上看着你呢。',"We've got you on the map.",start=358,end=418,dur=60)

sun=O['太阳'];cloud=[(1,.62),(60,.50),(120,.36),(183,.40),(262,1.0),(340,1.10),(420,1.02)]
SUN=9.0
H.key(sun.data,'energy',[(f,SUN*v) for f,v in cloud])
for n in('光口_西0','光口_西1'):
    d=O[n].data;d.color=(.62,.76,1);H.key(d,'energy',[(f,2.2*(.7+.3*v)) for f,v in cloud])
for n in('台灯左_灯','台灯右_灯'):O[n].data.energy=.7
for n in('台灯左灯泡','台灯右灯泡'):
    for m in O[n].data.materials:
        for x in m.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED':x.inputs['Emission Strength'].default_value*=.08
            if x.type=='EMISSION':x.inputs['Strength'].default_value*=.08
w=sc.world.node_tree.nodes['日'];w.inputs['Strength'].default_value=.10
sc.view_settings.exposure=1.25

b=H.light('床面反光','AREA',(-.2,1.9,1.9),(0,1.9,.7),1,1.4,(1,.66,.36));H.key(b.data,'energy',[(1,.25),(183,.2),(270,3.0),(420,3.0)])

tv=H.light('电视光','AREA',(1.35,-2.2,1.25),(.35,2.0,.8),4,.9,(.55,.72,1),.55);f=1;v=.8
while f<=N:
    q=R.random();v=max(.25,min(1.6,v+R.uniform(-.22,.22))) if q<.72 else R.choice([.3,.55,1.0,1.45])
    tv.data.energy=11*v;tv.data.keyframe_insert('energy',frame=f);f+=R.randint(1,3) if q<.72 else R.randint(9,30)
H.linear(tv.data)

gm=H.emit('灰尘',(1,1,1),0);gm.node_tree.nodes.clear();n=gm.node_tree;df=n.nodes.new('ShaderNodeBsdfDiffuse');tl=n.nodes.new('ShaderNodeBsdfTranslucent');ad=n.nodes.new('ShaderNodeAddShader');ou=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(df.outputs[0],ad.inputs[0]);n.links.new(tl.outputs[0],ad.inputs[1]);n.links.new(ad.outputs[0],ou.inputs[0])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);d0=bpy.context.object;d0.hide_render=True;d0.hide_viewport=True;d0.data.materials.append(gm);col=sc.collection
for i in range(240):
    o=D.objects.new('灰尘',d0.data);col.objects.link(o);r=R.uniform(.00022,.00062);o.scale=(r,r*R.uniform(.5,1),r*R.uniform(1,2.2))
    p=Vector((R.uniform(-1.3,1.1),R.uniform(1.1,2.9),R.uniform(.80,1.45)));v=Vector((R.uniform(.0,.05),R.uniform(-.02,.03),R.uniform(-.03,.008)))/30;a=R.uniform(0,6);w_=R.uniform(.01,.03)
    for f in range(1,N+31,30):
        o.location=p+v*f+Vector((math.sin(a+f*w_)*.012,math.cos(a*2+f*w_*.8)*.012,math.sin(a*3+f*w_*1.3)*.008));o.keyframe_insert('location',frame=f)

for i,n in enumerate(('枕头_第四位','枕头_小雨','枕头_玛姬','枕头_维多利亚')):
    o=O.get(n);k=o and o.data.shape_keys and o.data.shape_keys.key_blocks.get('坑')
    if k:
        for f,v in([(1,1.0),(212,.95),(248,.52),(300,.34),(420,.16)] if i==1 else [(1,1.0),(420,.86)]):k.value=v;k.keyframe_insert('value',frame=f)

sm=H.emit('手机音量条',(.10,.95,.30),2.0);ph=O['26_手机_把手'];say=[(10,112,1.0),(125,178,.7),(185,258,.7),(271,304,.85),(310,352,1.0),(358,414,.9)]
for i in range(15):
    me=D.meshes.new('bar');me.from_pydata([(-.0011,-.5,0),(.0011,-.5,0),(.0011,.5,0),(-.0011,.5,0)],[],[(0,1,2,3)]);me.materials.append(sm);o=D.objects.new('手机音量条',me);col.objects.link(o);o.parent=ph;o.location=((i-7)*.0036,.013,.0095)
    f=1
    while f<=N:
        l=max((g*min(1,(f-a+2)/6,(b_-f+4)/8) for a,b_,g in say if a-2<=f<=b_+4),default=0);h=.0011+max(0,l)*.020*math.exp(-((i-7)/4.6)**2)*(.25+.75*abs(math.sin(f*.23+i*.9)*math.sin(f*.071+i*.37+1)))*(1 if (f//19)%4 else .35)
        o.scale=(1,h,1);o.keyframe_insert('scale',frame=f);f+=3
for k in range(16):
    o=O.get('26_手机计时_%02d'%k)
    if not o:continue
    for f in range(1,N+2,30):
        o.hide_render=o.hide_viewport=((f-1)//30!=k);o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)

dot=O['26_圆点_把手'];rg=O['26_圆点波纹'];f=1
while f<=N:
    rg.scale=(1,1,1);rg.color=(1,1,1,.95);rg.keyframe_insert('scale',frame=f);rg.keyframe_insert('color',frame=f)
    rg.scale=(2.7,2.7,1);rg.color=(1,1,1,0);rg.keyframe_insert('scale',frame=f+34);rg.keyframe_insert('color',frame=f+34);rg.keyframe_insert('scale',frame=f+41);rg.keyframe_insert('color',frame=f+41);f+=42
H.linear(rg);d0_=dot.location.copy()
H.key(dot,'location',[(1,d0_),(378,d0_),(396,d0_+Vector((.007,.0014,0))),(420,d0_+Vector((.024,.0040,0)))])

A=Vector
pos=[(1,(.22,.98,.945)),(60,(.285,1.09,.930)),(112,(.31,1.30,.915)),(172,(.36,1.50,.930)),(262,(.47,1.45,.985)),(312,(.48,1.50,.985)),(385,(.44,1.72,.955)),(420,(.425,1.755,.95))]
lk=[(1,(PN.x-.06,PN.y-.02,PN.z+.01)),(60,(PN.x-.05,PN.y-.02,PN.z+.005)),(108,(PN.x-.035,PN.y-.005,PN.z+.005)),(168,(PH.x-.005,PH.y,PH.z+.01)),(262,(PH.x+.045,PH.y+.10,PH.z+.03)),(312,(PH.x+.055,PH.y+.12,PH.z+.035)),(366,(TB.x+.02,TB.y,TB.z-.02)),(420,(TB.x+.015,TB.y,TB.z-.015))]
cam=H.camera(N,pos,lk,lens=[(1,56),(112,66),(180,66),(262,48),(312,48),(385,50),(420,52)],shake=.45,seed=6)
for l in cam.data.animation_data.action.layers:
    for st in l.strips:
        for bag in st.channelbags:
            for fc in [x for x in bag.fcurves if 'dof' in x.data_path]:bag.fcurves.remove(fc)
look.lowkey(key=['太阳','床面反光','电视光','光口'],fill=1)
look.wear(.6,skip=('亚麻','26_','灰尘','手机','圆点','外_','床'))
if not os.environ.get('PV_FAST'):look.haze(.014,box=((-3.25,-2.9,.02),(3.25,2.95,3.0)),color=(1,.95,.88),aniso=.6)
look.camera(cam,focus=[(1,LT),(50,LT),(86,NB),(128,NB),(152,PH),(312,PH),(346,TB),(420,TB)],depth=.085,frames=(1,N))
T.finish(cam)
