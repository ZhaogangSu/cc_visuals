"""render script"""
import sys,math,bpy,look
from h19 import *
import puffer_jacket as PJ
n=[0]
VW=[dict(p=(-.55,-2.3,.95),t=(.06,0,.50),l=50),dict(p=(.42,-1.05,.80),t=(.06,-.03,.56),l=60),dict(p=(-.42,-.95,.98),t=(-.12,-.05,.66),l=62),dict(p=(1.3,-.9,1.1),t=(.03,.12,.50),l=50)]
def make(**k):
    r=PJ.make(rot=math.radians(90));light('TORCH','SPOT',(.95,-2.3,1.25),260,(1.,.95,.84),.012,at=(.03,0,.52),angle=.52);return r
_c=look.camera
def cam(c,**k):
    v=VW[n[0]%4];n[0]+=1
    for o in bpy.data.objects:
        if o.name in('KEY','WARM') and 'z' not in o:o['z']=1;o.data.energy*=.10
    i=int(sys.argv[-1].split(',')[n[0]-1]) if ',' in sys.argv[-1] or n[0]==1 else 0;v=VW[i%4];tl=bpy.data.objects['TORCH'];tl.data.energy=0 if i>=4 else 260
    if i>=4:
        for o in bpy.data.objects:
            if o.name in('KEY','WARM'):o.data.energy*=2.5
    c.location=v['p'];c.data.lens=v['l'];d=Vector(v['t'])-Vector(v['p']);c.rotation_euler=d.to_track_quat('-Z','Y').to_euler();c.data.dof.use_dof=True;c.data.dof.focus_distance=d.length-.08;c.data.dof.aperture_fstop=5.6
look.camera=cam
