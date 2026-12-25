"""render script"""
import bpy,math,random
GROUPS={'TUBE_FRONT':(('日光灯_前2_光',1.),('日光灯_前1_光',.0)),'TUBE_BACK':(('日光灯_里2_光',1.),('日光灯_里1_光',.15)),'SHRINE':(('SHRINE_KEY',1.),('SHRINE_LAMP',.06)),'DAWN':(('DAWN_DOOR',1.),('DAWN_WINDOW',.028)),'STREET':(('STREET_SODIUM',1.),),'TORCH':(('TORCH_SPOT',1.),),'EDGE':(('EDGE_L',1.),),'EDGE_R':(('EDGE_R',1.),),'DOOR':(('DOOR_WARM',1.),)}
MODES={'edge':dict(EDGE=4.2,SHRINE=.12,DAWN=1.2),'flicker':dict(TUBE_FRONT=3.6,TUBE_BACK=2.4,SHRINE=.10,STREET=.5,DAWN=.6),'shrine':dict(SHRINE=1.6,DAWN=9.)}
FLICK=((-11,0),(-1,0),(0,.85),(1,.60),(2,0),(12,0),(13,.55),(14,.30),(15,0),(17,0),(18,.95),(19,.80),(20,.35),(22,.70),(27,.70),(29,.28),(31,1.))
def _o(n): return bpy.data.objects.get(n)
def _tube(o,w,f=None):
    """render script"""
    m=bpy.data.materials.get(o.name[:-2]+'_管')
    if not m: return
    i=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']; i.default_value=w*3.6
    if f is not None: i.keyframe_insert('default_value',frame=f)
def key(group,vals):
    """render script"""
    L=[]
    for n,k in GROUPS[group]:
        o=_o(n)
        if not o: continue
        d=o.data; d.animation_data_clear(); o.hide_render=False; o.animation_data_clear(); L.append(o)
        if isinstance(vals,(int,float)): d.energy=vals*k; _tube(o,vals*k); continue
        for f,v in vals: d.energy=v*k; d.keyframe_insert('energy',frame=f); _tube(o,v*k,f)
    return L
def rig(mode,start=12,frames=None,exposure=2.,power=None):
    """render script"""
    s=bpy.context.scene; W={**{g:0 for g in GROUPS},**MODES[mode],**(power or {})}; mine={n for g in GROUPS.values() for n,_ in g}; N=frames or s.frame_end
    for o in s.objects:
        if o.type=='LIGHT' and o.name not in mine: o.hide_render=True
    for n in('日光灯_前1_管','日光灯_前2_管','日光灯_里1_管','日光灯_里2_管'):
        m=bpy.data.materials.get(n)
        if m: next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=0
    out={}
    for g,w in W.items():
        if mode=='flicker' and g.startswith('TUBE'): out[g]=key(g,[(max(1,start+f),w*v) for f,v in FLICK])
        elif mode=='shrine' and g=='SHRINE': r=random.Random(7); out[g]=key(g,[(f,w*(1+.05*math.sin(f*.31)+.03*math.sin(f*.83)+r.uniform(-.015,.015))) for f in range(1,N+3,3)])
        else: out[g]=key(g,w)
    for g,L in out.items():
        for o in L:
            if W[g]==0: o.hide_render=False
    s.view_settings.exposure=exposure
    for n in s.world.node_tree.nodes if s.world and s.world.node_tree else ():
        if n.type=='BACKGROUND': n.inputs[1].default_value=.03 if mode!='shrine' else .10
    return out
