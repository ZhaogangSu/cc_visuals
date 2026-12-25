"""render script"""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.abspath(os.path.join(HERE,'../../lib')))
from s02 import *; from s02 import _spline; import look, text3d as T;
S,N=begin('02-09',.6); van=load_van(light=1); O=D.objects; RAD=math.radians; F_CUT=405
FT=[250,265,280,295,310,325,340,352]
F_SCUFF,F_UP1,F_UP2=362,374,382
if 'HEARSE' in D.collections: D.collections['HEARSE'].hide_render=True
O['DOOR_SHUT'].hide_render=True; D.collections['DOOR_OPEN'].hide_render=False
for o in D.collections['DOOR_OPEN'].objects: o.hide_render=False
if 'metal_trash_can.001' in O: O['metal_trash_can.001'].location=(-3.7,-5.6,.15)

from s02_snowfield import build
for o in O:
    if o.name.startswith('slush'): o.hide_render=True; o.hide_viewport=True
SF=build(fine=float(os.environ.get('SNOW_FINE') or ('.006' if os.environ.get('PV_R','960')!='960' else '.0035')))
SF.walk(frames=FT,rise=(F_SCUFF,F_UP1,F_UP2)); PIT=SF.PIT; print('脚印',[[round(v,2) for v in p[:3]] for p in SF.STEPS],PIT)

def spot(n,p,to,en,col,deg,size,blend=.6):
    l=D.lights.new(n,'SPOT'); l.energy=en; l.color=col; l.spot_size=RAD(deg); l.spot_blend=blend; l.shadow_soft_size=size; o=link(O.new(n,l)); o.location=p; o.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); return o
key=spot('K_DOOR',(-4.76,2.45,2.86),(-1.3,2.6,.05),380,(1,.68,.38),112,.05)
spot('K_SPILL',(-5.95,2.47,.88),(-1.6,2.9,.10),45,(1,.64,.32),84,.07)
for f in range(1,N+1,4):
    key.data.energy=380*(1+.035*noise.noise((f*.05,1,1))-.45*math.exp(-((f-118)/8)**2)-.35*math.exp(-((f-243)/7)**2)); key.data.keyframe_insert('energy',frame=f)
spot('K_EDGE',(-.62,5.22,.52),(-1.12,1.2,.0),70,(1,.72,.42),40,.05)
spot('K_WINDOW',(-4.6,7.4,.80),(-2.2,5.6,.16),10,(1,.62,.28),60,.12)

import s02_terminal as TM
bpy.context.view_layer.update(); TM.in_van(van)
TF=[496,502,508,513,519,524,533,541,547,553,559,565,571,578,585,600]
print('敲字',TM.type_text(TF[0],'casket salesman?',frames=TF)); TM.replay(N-119,hold=3)
for n,dy in(('转椅1',-.45),('转椅2',.75)):
    c_=next((o for o in van.children_recursive if o.name.startswith(n)),None)
    if c_: c_.location.y+=dy; c_.location.x+=.10
for o in van.children_recursive:
    if o.name.startswith(('盒边','三角盒','价签')): o.hide_render=True; o.hide_viewport=True

PO=[(1,(-.30,-.75,.40)),(80,(-.16,-.35,.40)),(145,(-.10,.70,.42)),(214,(-.12,2.30,.56)),(300,(-.66,2.86,.56)),(404,(-.80,3.02,.54))]
LO=[(1,(-4.6,2.30,.34)),(30,(-3.6,1.70,.24)),(82,(-1.10,.72,.02)),(134,(-1.10,2.05,.02)),(168,(-1.36,3.25,.22)),(208,(-1.76,4.72,1.20)),(228,(-1.77,4.78,1.10)),(268,(-1.98,5.05,.27)),(318,(-1.98,5.05,.24)),(362,(-1.86,4.40,.18)),(404,(-1.82,4.22,.16))]
ZO=[(1,85),(80,72),(150,64),(222,66),(268,62),(345,62),(404,66)]
NM,UPV,NL,UL=TM.normal('R'),TM.up('R'),TM.normal('L'),TM.up('L'); RT=UPV.cross(NM).normalized(); RL=UL.cross(NL).normalized()
CELL=TM.cell(.42); K1,K2=TM.key('d'),TM.key('k'); KB=Vector((-NM.x,-NM.y,0)).normalized(); UZ=Vector((0,0,1)); M1=TM.at('L',900,285)
PI=[(F_CUT,CELL+NM*.46-RT*.12+UPV*.05),(488,CELL+NM*.37-RT*.07+UPV*.03),(489,K1-KB*.30-RT*.10+UZ*.125),(533,K2-KB*.30-RT*.12+UZ*.120),(567,CELL+NM*.36-RT*.03+UPV*.02),(606,CELL+NM*.33+RT*.01+UPV*.015),(645,M1+NL*.50+RL*.13+UL*.02),(N,M1+NL*.44+RL*.10+UL*.015)]
LI=[(F_CUT,CELL),(488,CELL),(489,K1),(533,K2),(567,CELL+RT*.004),(606,CELL+RT*.008),(645,M1),(N,M1)]
ZI=[(F_CUT,85),(488,85),(489,75),(533,75),(567,85),(606,85),(645,75),(N,78)]
def seg(K,f):
    for (a,x_),(b,y_) in zip(K,K[1:]):
        if f<=b: u=ease(a,b,f); return x_+(y_-x_)*u if not isinstance(x_,Vector) else x_.lerp(y_,u)
    return K[-1][1]
PO=[(f,Vector(p)) for f,p in PO]; LO=[(f,Vector(p)) for f,p in LO]
cd=D.cameras.new('TAKE'); cam=link(O.new('TAKE',cd)); cd.sensor_width=36; cd.clip_start,cd.clip_end=.03,200; cd.dof.use_dof=True; cd.dof.aperture_ratio=1.33; cam.rotation_mode='QUATERNION'; S.camera=cam; last=None
def shot(f,kf):
    global last
    t=f/30; out=f<F_CUT
    p,l=(_spline(PO,f),_spline(LO,f)) if out else (seg(PI,f),seg(LI,f)); z=_spline(ZO,f) if out else seg(ZI,f); d=l-p; D_=d.length
    a=RAD(.42)*.5*min(1,35/z)*(1.0 if out else 1); e=lambda k,s:noise.noise((t*s,k*7.3,2))+.45*noise.noise((t*s*2.7,k*3.1,11))
    Q=d.to_track_quat('-Z','Y')@Euler((e(1,.55)*a,e(2,.5)*a,e(3,.4)*a*1.2)).to_quaternion()
    if last and Q.dot(last)<0: Q=-Q
    last=Q; cam.location=p+Vector((e(4,.5),e(5,.45),e(6,.6)))*(.003 if out else .0007); cam.rotation_quaternion=Q; cd.lens=z; cd.dof.focus_distance=D_; dep=(.20-.15*math.exp(-((f-215)/26)**2)) if out else .10
    cd.dof.aperture_fstop=max(1.8,min(16,dep*z*z/(2*.025*D_*1000)))
    for q_,at_ in((cam,'location'),(cam,'rotation_quaternion'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')): q_.keyframe_insert(at_,frame=kf)
CUTS=(F_CUT,489)
for f in range(1,N+1):
    if f in CUTS: shot(f,f-.5)
    shot(f,f)
for b in(cam,cd):
    for c_ in curves(b):
        for k in c_.keyframe_points:
            k.interpolation='CONSTANT' if any(abs(k.co.x-c+1)<.01 for c in CUTS) else 'LINEAR'

snow((-1.9,3.2),(7,11,3.2),F_CUT,density=16,speed=.8,wind=(.18,-.1),flake=.0030,seed=9)

import colorsys
inv={sl.material for o in van.children_recursive for sl in getattr(o,'material_slots',())}
def tinted(c): h_,s_,v_=colorsys.rgb_to_hsv(*c[:3]); return s_>.5 and not .03<h_<.15
for o in O:
    if o.type=='LIGHT' and not o.name.startswith(('K_','灯_')) and o not in van.children_recursive and tinted(o.data.color): o.data.energy=0; o.hide_render=True
for m in D.materials:
    if m in inv or 'snow' in m.name or m.name.startswith('屏') or not m.node_tree: continue
    t=m.node_tree
    for n in list(t.nodes):
        if n.type not in('BSDF_PRINCIPLED','EMISSION'): continue
        c=n.inputs['Emission Color' if n.type=='BSDF_PRINCIPLED' else 'Color']; st=n.inputs['Emission Strength' if n.type=='BSDF_PRINCIPLED' else 'Strength']; k=.01 if not c.is_linked and tinted(c.default_value) else .1
        if st.is_linked: q=t.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=k; a_=st.links[0].from_socket; t.links.new(a_,q.inputs[0]); t.links.new(q.outputs[0],st)
        else: st.default_value*=k
look.wear(.15,skip=('snow','屏','curb','concrete','road'))

look.lowkey(key=['K_','灯_屏','灯_桌灯'],fill=.012)
for n in (S.world.node_tree.nodes if S.world and S.world.node_tree else ()):
    if n.type=='BACKGROUND':
        q=n.inputs['Strength']
        if q.is_linked: print('夜空强度接了线，没压'); continue
        v_=q.default_value; print('夜空',v_)
        for f_,k_ in((1,.13),(F_CUT-.5,1)): q.default_value=v_*k_; q.keyframe_insert('default_value',frame=f_)
        for fc in curves(S.world.node_tree):
            for k in fc.keyframe_points: k.interpolation='CONSTANT'
for f_ in D.fonts:
    if f_.filepath!='<builtin>' and not f_.packed_file: f_.pack()
def only(o,a,b):
    if o.hide_render or (o.animation_data and o.animation_data.action and any('hide_render' in c.data_path for c in curves(o))): return
    for f,h in((1,a>1),(F_CUT-1,a>1),(F_CUT,b<F_CUT)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
for o in van.children_recursive:
    if o.type in('MESH','CURVE','FONT'): only(o,F_CUT,N)
for o in list(O):
    if o.name.startswith('snowfield_'): only(o,1,F_CUT-1)
end('02-09',cam)
