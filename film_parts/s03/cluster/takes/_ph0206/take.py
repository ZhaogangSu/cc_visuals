import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import s02_photos as PH
S,N=begin('_ph0206',.6)
for o in list(S.objects): o.hide_render=True
van=link(D.objects.new('v',None)); van.rotation_euler=(0,0,math.pi); van.location=VAN
R=PH.hang(van,N,sway=False); L=R['layout']; bpy.context.view_layer.update()
def lt(n,p,t,e,col,sz): l=D.lights.new(n,'AREA'); l.energy=e; l.size=sz; l.color=col; o=link(D.objects.new(n,l)); o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
c=L[2]['loc'];
for i in(0,2,5,8):
    c=L[i]['loc']; lt('rake',V(c.x-.45,c.y+.12,c.z+.10),V(*c),2.2,(.55,.85,1),.12)
lt('back',V(.48,-2.75,2.07),V(.15,.9,1.99),120,(1,.6,.27),.2)
for n in S.world.node_tree.nodes if S.world and S.world.node_tree else []:
    if n.type=='BACKGROUND': n.inputs[1].default_value=.02
az=math.radians(28); keys=[]
def cam(i,d,dx,dz,f):
    c=L[i]['loc']; t=c+Vector((-math.cos(az)*dx,-math.sin(az)*dx,dz)); p=t+Vector((-math.sin(az)*d,math.cos(az)*d,.0)); return (f,V(*p),V(*t),100)
C=[cam(0,.62,0,-.03,1),cam(2,.40,0,-.012,2),cam(5,.45,.01,-.045,3),cam(9,.35,0,.02,4)]
cd=D.cameras.new('c'); co=link(D.objects.new('c',cd)); S.camera=co; cd.lens=100; cd.clip_start=.02; cd.dof.use_dof=True; cd.dof.aperture_fstop=8
for f,p,t,l in C:
    co.location=p; co.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler(); cd.dof.focus_distance=(t-p).length
    for a in('location','rotation_euler'): co.keyframe_insert(a,frame=f)
    cd.dof.keyframe_insert('focus_distance',frame=f)
def _tex(s,d=None): s.cycles.texture_limit_render='2048'
bpy.app.handlers.frame_change_pre.append(_tex)
