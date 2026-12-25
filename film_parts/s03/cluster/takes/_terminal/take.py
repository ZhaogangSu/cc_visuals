"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib')))
from s02 import *; import s02_terminal as TM, look
S,N=begin('_terminal',1.0); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.render.use_motion_blur=False
S.world=S.world or D.worlds.new('w'); S.world.use_nodes=True; S.world.node_tree.nodes['Background'].inputs[1].default_value=0
t=TM.build((0,0,.75)); fs=TM.type_text(80,'casket salesman?',7); L=TM.replay(140); print('打字',fs,'重放',L)

n=TM.NT('桌'); tc=n.n('TexCoord').outputs['Object']; a=n.noise(tc,7,5,.6,.5); b=n.noise(tc,40,2,.5,0,(1,30,1)); n.l(n.mix(n.mr(a,.35,.7),(.24,.225,.20),(.15,.135,.115)),n.I['Base Color']); n.l(n.M('ADD',.34,n.M('MULTIPLY',n.noise(tc,22,5,.65,1),.35)),n.I['Roughness']); n.l(n.bump(n.M('ADD',n.noise(tc,900,3,.6),n.M('MULTIPLY',n.mr(b,.62,.68),-.6)),.35,.00025),n.I['Normal'])
TM.solid('桌',TM.rbox(1340,610,30,20,6,4,0,-30,0),n.m,t.root); w=mat('墙',(.05,.05,.052),.6); TM.solid('墙',TM.rbox(3000,1600,20,5,1,1,0,500,0),w,t.root,Matrix.Translation((0,.42,0))@Matrix.Rotation(math.radians(90),4,'X'))
def lamp(p,to,e,size,col):
    l=D.lights.new('K','AREA'); l.energy=e; l.size=size; l.color=col; o=link(D.objects.new('K',l)); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False
lamp((-1.05,-.02,1.30),(.05,-.17,.76),4.2,.09,(1,.62,.30))
R,U_=TM.normal('R'),TM.up('R'); RL,UL=TM.normal('L'),TM.up('L'); X=Vector((1,0,0)); kk=TM.key('k');
C=[(1,TM.cell(.45)+R*.50-X*.10+U_*.03,TM.cell(.5),85,.25),(60,TM.key('h')+Vector((-.14,-.27,.13)),TM.key('j'),80,.12),(100,TM.key('g')+Vector((.10,-.30,.17)),TM.key('f'),60,.14),(150,TM.at('L',900,300)+RL*.55+X*.08,TM.at('L',900,300),80,.25),(200,Vector((-.28,-1.15,1.22)),Vector((.0,-.02,.93)),50,.35),(240,TM.cell(.1)+R*.16-X*.03,TM.cell(.08),90,.12),(270,TM.at('L',100,200)+RL*.46+X*.10+UL*.03,TM.at('L',20,230),65,.30)]
cd=D.cameras.new('TAKE'); cam=link(D.objects.new('TAKE',cd)); S.camera=cam; cd.clip_start=.01; cd.dof.use_dof=True
for f,p,l,z,dep in C:
    d=(l-p).length; cam.location=p; cam.rotation_euler=(l-p).to_track_quat('-Z','Y').to_euler(); cd.lens=z; cd.dof.focus_distance=d; cd.dof.aperture_fstop=max(2,min(22,dep*z*z/(2*.025*d*1000)))
    for q,a in((cam,'location'),(cam,'rotation_euler'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')): q.keyframe_insert(a,frame=f)
for q in(cam,cd):
    for c in curves(q):
        for k in c.keyframe_points: k.interpolation='CONSTANT'
