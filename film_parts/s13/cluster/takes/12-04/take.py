
import bpy,sys,os,math
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K,s12liquid as W
from mathutils import Vector
N=660;S=K.start(N);O=bpy.data.objects;L=K.look(N)
E0=L.data.energy;K.key(L.data,'energy',[(1,E0),(150,E0),(235,E0*.72),(620,E0*.72)])
O['茶水'].hide_render=True
for n in ('铁柱.001','柱帽.001','柱脚.001'):O[n].hide_render=True
HIS=Vector((-.27,9.93,.7645));RIC=Vector((.55,9.94,.7645))

c2=O['茶杯_客2'];b=c2.location.copy()
for o in (c2,):
    x=o.location.x;y=o.location.y;K.key(o,'location',[(200,x),(201,x+.021)],index=0,kind='CONSTANT');K.key(o,'location',[(200,y),(201,y-.012)],index=1,kind='CONSTANT')
n=40;rv=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),0) for r in (.017,.0195) for i in range(n)]
ring=K.mesh('湿印',rv,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(int(n*.8))],K.mat('湿',(.05,.018,.008),.04,coat=1));ring.location=(RIC.x,RIC.y,.7412);K.vis(ring,[(1,False),(201,True)])
for i,n_ in enumerate(('茶杯_客2','盖碗_盖','公道杯','茶杯3','茶杯4','茶杯5')):K.tremble(O[n_],N,.00035,seed=i+5,mask=[(1,1),(528,1),(531,.15),(600,.15),(625,1)])

src=O['公道杯'];K.vis(src,[(1,True),(56,False),(612,True)])
tea_m=K.mat('流着的茶',(.62,.26,.05),.02,trans=.85,coat=1)
def pour(tag,cup,a,b,cut=False):
    lip=cup+Vector((0,.012,.098));p=O.new('续茶_'+tag,src.data);S.collection.objects.link(p);p.rotation_euler=(math.radians(-62),0,math.radians(180))
    p.scale=src.matrix_world.to_scale();bpy.context.view_layer.update()

    M=p.rotation_euler.to_matrix();vs=[M@Vector([v.co[i]*p.scale[i] for i in range(3)]) for v in p.data.vertices];zt=max(v.co.z for v in p.data.vertices);rim=[q for q,v in zip(vs,p.data.vertices) if v.co.z>zt-.004] or vs;low=min(rim,key=lambda q:q.z)
    home=lip-low;up=home+Vector((0,.05,.20))
    K.key(p,'location',[(a-14,up),(a-2,home),(b+(74 if cut else 4),home),(b+(84 if cut else 16),up)]);K.vis(p,[(1,False),(a-15,True),(b+(86 if cut else 18),False)])
    return lip,p
lipR,pitR=pour('客2',RIC,70,150);lip,pit=pour('他',HIS,414,529,cut=True)

his=W.surface('茶_他',HIS,.0265,[(1,0)],frames=N,cup='茶杯_客1',buzz=0)
ric=W.surface('茶_客2',RIC,.0265,[(1,-.013),(72,-.013),(150,0),(200,0),(201,-.019,'cut')],frames=N,cup='茶杯_客2',buzz=1,land=(-.004,.002))
W.stream(ric,70,150,lip=lipR,jug=pitR);EV=W.stream(his,414,529,cut=True,lip=lip,jug=pit);print('茶水的声音帧',EV['events'] if isinstance(EV,dict) else EV)

import s13_props as PR
G=PR.gun_crate(at=(.80,11.72,.60),rot=0,light=4.5)
K.key(G['light'].data,'energy',[(1,1.),(150,1.),(190,4.5),(262,4.5),(330,.8)])

import chair;chair.back(619,.10,twist=3.);print('椅子的声音',chair.hits())
import s12mess as M;M.mess(off=-660,lip=(.135,10.335,.794))

for i,(p,q,am) in enumerate(((HIS,1.1,None),(RIC,1.1,[(1,.4),(80,1),(200,1),(210,.35)]),((.17,10.37,.815),.8,None),((.95,10.4,.95),1.3,None))):K.steam(f'热气{i}',p,h=.2,r=.026,density=15*q,frames=N,seed=i*3,amount=am)

A=K.say_line('翁老板','kill',(0,0,2),words=(0,4));A=K.say_line('翁老板','kill',(0,0,2),words=(4,9),shift=.25);K.say_line('Richie','nice',(0,0,2),sub='Very nice.');K.T.narr('翁老板以为，他们听不懂中文。',352,452);K.say_line('他','understand',(0,0,2))

cam=K.camera(N,[(1,(-.95,8.35,1.02),(.10,10.35,1.10),32),(38,(-.35,8.75,1.02),(.42,10.1,.93),36),(72,(.36,9.36,.93),(.545,9.95,.805),46),(145,(.47,9.40,.925),(.55,9.95,.80),48,(.55,9.93,.775)),
 (188,(.50,9.42,.99),(.74,11.3,.70),48,(.76,11.62,.62)),(255,(.47,9.40,.99),(.75,11.3,.70),52,(.76,11.62,.62)),(300,(.42,9.38,.96),(.56,9.98,.765),46,(.57,9.92,.765)),(335,(.34,9.38,.93),(.48,9.98,.765),45,(.57,9.92,.765)),
 (408,(-.42,9.46,.862),(-.250,9.95,.776),50,(-.27,9.92,.785)),(530,(-.45,9.53,.842),(-.256,9.94,.779),54,(-.27,9.92,.785)),(604,(-.44,9.55,.836),(-.258,9.94,.776),58,(-.27,9.92,.785)),
 (624,(-.42,9.50,.90),(.06,10.4,.84),45,(.17,10.37,.80)),(N,(-.36,9.52,.93),(.13,10.5,.84),42,(.15,10.35,.79))],shake=.55,fstop=6.3,seed=4)
K.done(cam)
