
import bpy,math,random
_o=lambda n:bpy.data.objects[n]
def _k(o,p,f,i=-1):o.keyframe_insert(p,index=i,frame=f)
def 摇把(f0,圈=3,每圈=40):
    """render script"""
    k=_o('CRANK');k.parent=_o('KEYHOLE_POS');y0=-.018
    for f,y in((f0,.06),(f0+18,y0)):k.location=(0,y,0);_k(k,'location',f)
    f=f0+26
    for i in range(圈*2):
        k.rotation_euler=(0,math.pi*i,0);_k(k,'rotation_euler',f);f+=每圈//2-3;k.rotation_euler=(0,math.pi*(i+1),0);_k(k,'rotation_euler',f);f+=3
    return f
def 开盖(f0,帧=50,哪片=('HEAD','FOOT'),度=100):
    for i,n in enumerate(哪片):
        h=_o(f'LID_{n}_HINGE');a=f0+i*7
        for f,d in((a,0),(a+5,1.5),(a+int(帧*.8),度*1.02),(a+帧,度)):h.rotation_euler.y=-math.radians(d);_k(h,'rotation_euler',f,1)
def 蹦图钉和掀绒布(f0,帧=45,种子=3):
    """render script"""
    r=random.Random(种子);kb=_o('VELVET_SHEET').data.shape_keys.key_blocks
    for i in range(1,9):
        for j in(i-1,i,i+1):
            if j>8:continue
            kb[f'掀开{i}'].value=1 if j==i else 0;kb[f'掀开{i}'].keyframe_insert('value',frame=f0+帧*j/8)
    for n in range(33*2+16):
        o=_o(f'TACK_{n:02d}');p=o.location.copy()
        if n<33:t=f0+1+r.random()*帧*.30
        elif n<66:t=f0+帧*(.80+.15*r.random())
        else:t=f0+帧*(.75-.65*(p.x/.28))*.9
        t=int(max(f0+1,t));v=(r.uniform(.1,.9)*(1 if p.x>0 else -.2),r.uniform(-.5,.5),r.uniform(1.1,2.2));s=[r.uniform(-20,20) for _ in range(3)];_k(o,'location',t-1);_k(o,'rotation_euler',t-1);e=o.rotation_euler.copy()
        for q in range(1,40):
            T=q/30;z=p.z+v[2]*T-4.9*T*T;o.location=(p.x+v[0]*T,p.y+v[1]*T,z);o.rotation_euler=[e[i]+s[i]*T for i in range(3)];_k(o,'location',t+q-1);_k(o,'rotation_euler',t+q-1)
            if z<-.05:break
        o.hide_render=False;_k(o,'hide_render',t);o.hide_render=True;_k(o,'hide_render',t+q)
def 撬板(f0,帧=36):
    """render script"""
    b=_o('PINE_BOARD_ROOT');p=b.location.copy();w=.276
    for t,d in((0,0),(5,1.2),(8,.8),(16,5),(20,4.2),(帧,78)):
        a=math.radians(d);b.rotation_euler.y=-a;b.location=(p.x-w+w*math.cos(a),p.y,p.z+w*math.sin(a));_k(b,'location',f0+t);_k(b,'rotation_euler',f0+t)
def 手机闪(f0,f1,亮=2.5,画面=0):
    """render script"""
    t=bpy.data.materials['S16_ph_screen'].node_tree.nodes;v=t['屏幕亮度'].outputs[0];t['屏幕画面'].outputs[0].default_value=画面;f=f0
    v.default_value=0;v.keyframe_insert('default_value',frame=f0-1)
    while f<f1:
        for d,x in((0,1),(26,1),(32,.35),(38,.35),(44,1),(59,1)):
            if f+d<f1:v.default_value=亮*x;v.keyframe_insert('default_value',frame=f+d)
        f+=60
    v.default_value=0;v.keyframe_insert('default_value',frame=f1)
