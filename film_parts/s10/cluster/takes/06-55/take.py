import sys,os,bpy,math
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.join(HERE,'..','_06b'),os.path.join(HERE,'..','..','lib')]
from mathutils import Vector, Matrix
import util as U, incar as I, text3d as T, car_dress as C, yard_dress as Y, look
frames,_=U.setup(HERE); DUR=frames/30; D=bpy.data.objects
PH_ON,PH_JUMP=8.0,9.0
SIT_L,SIT_R,SLAM_L,SLAM_R,LAND,THUD=1.7,2.35,4.0,4.5,12.6,13.9
PROPS=os.path.join(HERE,'..','..','props_s10'); sys.path.insert(0,PROPS); has=lambda n: os.path.exists(os.path.join(PROPS,n+'.py'))
U.hide('压车机','办公室')
Y.dress(level='far',headlights=True,air_strength=.8,passing_car=None); I.night()
c=C.dress(front=True,rear=True,fog=.0,beam=1.); C.key_fog([(0,.10),(4.6,.12),(9,.26),(15,.40)])

L0=Vector((1.03,6.1,1.85)); k=c['beam']; bpy.context.view_layer.update(); k.matrix_world=Matrix.Translation(L0) @ (Vector((.28,1.58,1.13))-L0).to_track_quat('-Z','Y').to_matrix().to_4x4(); k.data.energy=1150; k.data.spot_size=math.radians(15); k.data.shadow_soft_size=.11; k.visible_camera=False
ex=bpy.data.collections.new('灯不照的膜'); k.light_linking.receiver_collection=ex
for o in list(D):
    if o.name.startswith(('CD_气_L_风挡','L_风挡')): ex.objects.link(o)
for q in ex.collection_objects: q.light_linking.link_state='EXCLUDE'

w=U.light((.35,-1.25,1.28),.40,(1.,.62,.30),.5,'AREA',at=(.05,.8,1.1),name='街灯余光'); w.visible_glossy=False; w.visible_camera=False

for n,t1 in (('门_前左',SLAM_L),('门_前右',SLAM_R)):
    I.control(n,[(0,61),(SIT_L+.1,61),(SIT_L+.5,57.5),(SIT_R+.5,58.5)]+[(t1-.72+.72*k/22,58.5*(1-(k/22)**2.3)) for k in range(23)],'LINEAR')
I.sag([(SIT_L,0),(SIT_L+.45,.95),(SIT_R,.80),(SIT_R+.45,.48),(DUR,.45)],[(SIT_L,0),(SIT_L+.45,-.022),(SIT_R,-.018),(SIT_R+.45,-.030),(DUR,-.028)],
 [(SIT_L+.35,{'ry':.25,'z':-.006},1.5,2.6),(SIT_R+.35,{'ry':-.18,'z':-.004},1.5,2.6),(SLAM_L,{'ry':-.5,'z':.005},2.1,3.2),(SLAM_R,{'ry':.55,'z':-.005},2.1,2.8),(THUD,{'z':-.0030,'rx':.07},6.5,4.)],DUR)
I.rosary([(SIT_L+.2,'y',6),(SLAM_L,'y',9),(SLAM_R,'y',-9),(THUD,'x',4.)],DUR)
I.cabin_lights([(0,1),(SLAM_R,1),(SLAM_R+.35,.85),(6.9,0)],[(0,1),(SLAM_R+.5,1),(SLAM_R+.75,0)])

for dx in (0,1.9):
    q=U.light((-13+dx,-6.8,1.15),0,(1.,.74,.46),.09,'POINT',name='路过的车灯'); U.key(q,'location',[(9.3,(-13+dx,-6.8,1.15)),(11.9,(13+dx,-6.8,1.15))],'LINEAR'); U.key(q.data,'energy',[(9.2,0),(9.5,260),(11.7,260),(11.95,0)],'LINEAR'); q.visible_camera=False

I.port(*I.PORT,(LAND,DUR,I.LANDED)); I.landed_lamps(LAND)
U.light((14,186,24),7000,(1.,.62,.28),1.2,'AREA',at=(20,205,9),name='桥吊工作灯')
CUP=(.30,1.59,I.dash_z(.30,1.585)-.0008); I.coffee(CUP,[(SIT_L+.35,.8),(SIT_R+.35,.4),(SLAM_L,.8),(SLAM_R,.9),(THUD,1.)],DUR,steam=.7); I.dash_grit(CUP); I.crane_lamps()
for n in ('扶手上的咖啡','扶手上的咖啡纸套','INT_BODY_PAPERS'): D[n].visible_glossy=False

PH=I.phone(.085,PH_ON,PH_JUMP,13.0,'map_a.png','map_b.png')
I.slide_snow([(SLAM_L,.012),(THUD,.045)],DUR)

cam=U.camera([
 (0,(1.50,.70,1.315),(.16,1.58,1.135),58,(.30,1.58,1.15)),
 (1.7,(1.31,.76,1.312),(.12,1.57,1.130),57,(.30,1.58,1.15)),
 (3.0,(.96,.86,1.300),(-.16,1.33,1.12),51,(.05,1.4,1.12)),
 (4.0,(.61,.92,1.285),(-.52,1.20,1.09),45,(-.60,1.15,1.05)),
 (4.8,(.39,.91,1.280),(-.40,1.60,1.10),44,(-.30,1.5,1.08)),
 (6.0,(.21,.80,1.277),(.02,1.74,1.168),49,(0,1.2,1.2)),
 (7.2,(.165,.84,1.264),(.105,1.74,1.122),52,(0,1.2,1.2)),
 (9.7,(.165,.985,1.250),(.115,1.74,1.112),56,(0,1.2,1.2)),
 (10.9,(.185,1.075,1.240),(.225,1.74,1.186),54,(0,1.2,1.2)),
 (12.0,(.215,1.150,1.231),(.262,1.74,1.189),53,(0,1.2,1.2)),
 (13.88,(.243,1.255,1.2215),(.312,1.74,1.180),54,(0,1.2,1.2)),
 (15,(.250,1.290,1.2195),(.318,1.74,1.179),55,(0,1.2,1.2))],frames,shake=.35,fstop=5.6,seed=15)
cam.data.dof.aperture_ratio=1.33
cup=(.30,1.572,1.166); brew=(.30,1.580,1.165); port=(14,200,7)
I.focus(cam,[(0,cup),(2.6,cup),(3.9,(-.6,1.2,1.05)),(4.9,(-.3,1.5,1.05)),(6.2,(0,1.2,1.2)),(6.8,(0,1.2,1.2)),(7.6,PH),(10.0,PH),(10.9,port),(THUD-.10,port),(THUD+.18,brew),(DUR,brew)],DUR,stop=[(0,5.6),(9,5.6),(13,14)])
I.jolt(cam,[(SLAM_L,.0035,5.,5.),(SLAM_R,.0045,5.,5.),(THUD,.0016,6.5,4.)],DUR)
for o in list(D):
    if o.name.startswith(('扶手上的咖啡水','L_风挡下沿雪')):
        if o.name not in ex.objects: ex.objects.link(o)
for q in ex.collection_objects: q.light_linking.link_state='EXCLUDE'
look.wear(.8,skip=('cupphone','LOOK','L_','杯','霜','气','仪表台','棉絮','桥吊大灯','吊具灯','CD_','LI_','热气','扶手','咖啡'))

def say(who,zh,en,t0,t1): T.speak(who,zh,en=en,start=round(U.fr(t0)),dur=round((t1-t0)*30)).leave(round(U.fr(t1)))
say('Richie','他们怎么会知道灵车在这里？',"How'd they know it was here?",.5,3.4)
say('他','殡仪馆的 Dellarosa 先生说过，','Mr. Dellarosa at the funeral home told us:',7.2,10.2)
say('他','今天晚上六个男人几乎抬不动那口棺材。','tonight, six men could hardly lift the casket.',10.4,13.5)
T.finish(cam)
