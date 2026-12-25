"""render script"""
import bpy
PARTS=('hang','retract','fall')
def _obj(p,within=None):
    pool=within.all_objects if within else bpy.data.objects
    r=[o for o in pool if o.name.split('.')[0]=='drop_'+p]
    if not r: raise KeyError('drop_'+p)
    return r[0]
def _curve(idb,path):
    ad=idb.animation_data; a=ad.action
    try: return a.fcurve_ensure_for_datablock(idb,path)
    except AttributeError: return a.fcurves.find(path)
def _keys(idb,path,pts,mode='LINEAR'):
    """render script"""
    if idb.animation_data and idb.animation_data.action:
        for f in list(_all(idb)):
            if f.data_path==path: f.keyframe_points.clear()
    for f,v in pts:
        if '.' in path or path=='eval_time': setattr(idb,path,v)
        else: setattr(idb,path,v)
        idb.keyframe_insert(path,frame=f)
    for fc in _all(idb):
        if fc.data_path==path:
            for k in fc.keyframe_points: k.interpolation=mode
            fc.extrapolation='CONSTANT'; fc.update()
def _all(idb):
    a=idb.animation_data.action; out=[]
    try: return list(a.fcurves)
    except AttributeError: pass
    for l in a.layers:
        for s in l.strips:
            for b in s.channelbags: out+=list(b.fcurves)
    return out
def animate(f_gather,f_pinch,f_end,slow=1.,fps=None,within=None,ease=0.):
    sc=bpy.context.scene; fps=fps or sc.render.fps/sc.render.fps_base
    H,U,F=(_obj(p,within) for p in PARTS); th,tu,tf=(list(o['t_keys']) for o in(H,U,F)); touch=F['t_touch']; f0=f_pinch-.5
    A=.12
    def W(t):
        if t<=-A: return t-A*(slow-1)
        if t<=touch+.02: return t*slow
        return t+(touch+.02)*(slow-1)
    if ease:
        import math
        def W(t):
            if t<0: return t-(slow-1)*ease*(1-math.exp(t/ease))
            if t<=touch: return t*slow
            u=t-touch; return touch*slow+u+(slow-1)*ease*.5*(1-math.exp(-u/(ease*.5)))

    T=min(6.4,.72*(f_pinch-f_gather)/fps-(ease or A)*(slow-1)); fT=f0+W(-T)*fps; L=list(H['l_keys']); k=[]
    n=[i for i,t in enumerate(th) if t<-T]; l0=L[n[0]]; l1=L[n[-1]] if n else 1
    for i,t in enumerate(th):
        if t<-T:
            p=(L[i]-l0)/(L[n[-1]+1]-l0); k.append((f_gather+(fT-f_gather)*(1-(1-p)**(1/2.1)),10*i))
        else: k.append((f0+W(t)*fps,10*i))
    _keys(H.data.shape_keys,'eval_time',_mono(k))
    _keys(U.data.shape_keys,'eval_time',_mono([(f0+W(t)*fps,10*i) for i,t in enumerate(tu)]))
    c=1.; t1=(f_end-f0)/fps-(touch+(ease*.5 or .02))*(slow-1)
    if t1<4.: c=max(.1,(t1-.35)/(4.-.35))
    Q=lambda t: t if t<.35 else .35+(t-.35)*c
    _keys(F.data.shape_keys,'eval_time',_mono([(f0+W(Q(t))*fps,10*i) for i,t in enumerate(tf)]))
    for o,on in((H,[(f_gather-1,False),(f_pinch,True)]),(U,[(f_gather-1,True),(f_pinch,False)]),(F,[(f_gather-1,True),(f_pinch,False)])):
        for path in('hide_render','hide_viewport'): _keys(o,path,on,'CONSTANT')
    return dict(gather=f_gather,hang=round(fT,1),stretch=round(f0+W(-1)*fps,1),thread=round(f0+W(-.2)*fps,1),pinch=f_pinch,touch=round(f0+W(touch)*fps,2),settled=f_end)
def _mono(k):
    out=[]
    for f,v in k:
        f=round(f,4)
        if out and f<=out[-1][0]+.002: f=out[-1][0]+.002
        out.append((f,v))
    return out
