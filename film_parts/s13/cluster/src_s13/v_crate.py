exec(open('/root/w/ext/crates/src/view.py').read());load('crate')
OR=(.62,.155,.012,1);BL=(.018,.075,.27,1);GR=(.03,.16,.06,1)
C=[((-.02,-.72,.40),(.0,-.18,.16),50),((.55,-.35,.36),(.25,-.16,.22),50),((.95,-.75,.55),(.3,.1,.2),40)]
ob('菜筐_筐A',(0,0,0),.06,col=OR);ob('菜筐_筐B',(0,.0,.2225),.02,col=OR);ob('菜筐_筐C',(.62,.12,0),1.75,col=BL);ob('菜筐_筐B',(-.6,.1,0),-.1,col=GR);ob('菜筐_筐_轻',(.05,.62,0),0,col=OR)
c=cam(*C[0],4)
for i,(a,t,mm) in enumerate(C):
    c.location=a;c.rotation_euler=(Vector(t)-Vector(a)).to_track_quat('-Z','Y').to_euler();c.data.lens=mm;c.data.dof.focus_distance=(Vector(t)-Vector(a)).length
    for q in('location','rotation_euler'):c.keyframe_insert(q,frame=i+1)
    c.data.keyframe_insert('lens',frame=i+1);c.data.dof.keyframe_insert('focus_distance',frame=i+1)
