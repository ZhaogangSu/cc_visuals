"""render script"""
import bpy,random
AWAY=(.115,.462); STREET=(.42,.440); DOOR=(.460,.505); INSIDE=(.462,.572)
def _o(n):
    c=[o for o in bpy.data.objects if o.name==n or o.name.startswith(n+'.')]
    if not c: raise KeyError(n+' is not in this file: append the collection phone_tablet')
    return c
def curves(o):
    a=o.animation_data
    if not a or not a.action: return []
    return [c for l in a.action.layers for s in l.strips for b in s.channelbags if b.slot==a.action_slot for c in b.fcurves]
def _key(n,p,keys,interp='BEZIER',extra='CONSTANT'):
    for o in _o(n):
        path=f'["{p}"]'
        if o.animation_data and o.animation_data.action and o.animation_data.action.users>1: o.animation_data.action=o.animation_data.action.copy()
        for c in [c for c in curves(o) if c.data_path==path]: o.keyframe_delete(path) if False else [c.keyframe_points.remove(k) for k in list(c.keyframe_points)[::-1]]
        for f,v in sorted(keys): o[p]=float(v); o.keyframe_insert(path,frame=f)
        for c in curves(o):
            if c.data_path==path:
                c.extrapolation=extra
                for k in c.keyframe_points: k.interpolation=interp; k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
                c.update()
def fps(): r=bpy.context.scene.render; return r.fps/r.fps_base
def timer(start_seconds,f0,f1): _key('phone_screen','timer_s',[(f0,start_seconds),(max(f1,f0+1),start_seconds+(max(f1,f0+1)-f0)/fps())],'LINEAR','LINEAR')
def level(keys): _key('phone_screen','level',keys)
def dot(keys): _key('tablet_screen','dot_u',[(f,u) for f,u,v in keys]); _key('tablet_screen','dot_v',[(f,v) for f,u,v in keys])
def pulse(keys):
    ph=0.; out=[]; keys=sorted(keys)
    for (f,s),(g,_) in zip(keys,keys[1:]+[(keys[-1][0]+300,0)]): out.append((f,ph)); ph+=(g-f)/fps()/s
    _key('tablet_screen','breath',out+[(keys[-1][0]+300,ph)],'LINEAR','LINEAR')
def salon(keys): _key('tablet_screen','salon',keys)
def bright(phone=None,tablet=None):
    if phone: _key('phone_screen','bright',phone)
    if tablet: _key('tablet_screen','bright',tablet)
def speech(f0,f1,seed=1):
    r=random.Random(seed); f=f0; k=[(f0,.04)]
    while f<f1-8:
        for _ in range(r.randint(3,9)):
            f+=r.randint(2,4); k.append((min(f,f1-2),r.uniform(.35,1.))); f+=r.randint(2,3); k.append((min(f,f1-1),r.uniform(.12,.4)))
        f+=3; k.append((min(f,f1),.04)); f+=r.randint(5,16); k.append((min(f,f1),.04))
    d={a:b for a,b in k}; d[f1]=.04; level(list(d.items()))
def defaults():
    """render script"""
    timer(23*60+41,1,2); level([(1,.7)]); dot([(1,*STREET)]); pulse([(1,2.6)]); salon([(1,0.)])
    for n in ('phone_screen','tablet_screen'):
        for o in _o(n): o['idle_t']=0.
        _key(n,'idle_t',[(1,0.),(301,300/fps())],'LINEAR','LINEAR')
