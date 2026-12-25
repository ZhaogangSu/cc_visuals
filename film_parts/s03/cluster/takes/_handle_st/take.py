
import sys,os,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib')))
import bpy; from mathutils import Vector; import s02_handle as H
S=bpy.context.scene; S.frame_start=1; S.frame_end=8; D=bpy.data; S.view_settings.exposure=.6
C=D.cameras.new('c'); cam=D.objects.new('c',C); S.collection.objects.link(cam); S.camera=cam; C.sensor_width=36; C.dof.use_dof=True
for f,n in enumerate(('benz','esc2','esc','hearse')):
    h=H.place(n); l=D.lights.new('KEY','AREA'); l.energy=60; l.size=.35; l.color=(1,.6,.28); o=D.objects.new('KEY',l); S.collection.objects.link(o); o.visible_camera=False; o.location=h.eye+Vector((1.5,2.6,1.7)); o.rotation_euler=(h.eye-o.location).to_track_quat('-Z','Y').to_euler()
    for ff,w,mm in((f+1,.75,400),(f+5,2.0,200)):
        a=math.radians(-30 if n!='hearse' else 30); d=w*mm/36; p=h.eye+Vector((math.cos(a),math.sin(a),.05))*d; cam.location=p; cam.rotation_euler=(h.eye-p).to_track_quat('-Z','Y').to_euler(); C.lens=mm; C.dof.focus_distance=d; C.dof.aperture_fstop=11
        for q,k in((cam,'location'),(cam,'rotation_euler'),(C,'lens'),(C.dof,'focus_distance')): q.keyframe_insert(k,frame=ff)
