"""render script"""
import bpy, math, bmesh
from mathutils import noise, Vector

CAM_WIDE = ((.85, -.68, 1.20), (.330, -.12, .720), 75, 5.6)
CAM_CLOSE = ((.52, -.44, .90), (.235, -.145, .640), 75, 5.6)
def drop_old():
    """render script"""
    me = bpy.data.objects['INT_BODY_BELTS'].data; bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > .15 and v.co.y < .25], context='VERTS'); bm.to_mesh(me); bm.free()
def lights(K, body, k=1.):
    a = K.area('带子主光', (-.50, -.45, 1.27), (.33, -.10, .73), .08, 4.5*k, (.80, .90, 1.0), body); a.visible_camera = False
    return a
def _key(r, p, f, v): r[p] = float(v); r.keyframe_insert('["%s"]' % p, frame=f)
def _road(r, a, b, amp=.12):
    for f in range(a, b+1): _key(r, 'flut1', f, amp*noise.noise(Vector((f*.31, 1.7, 0)))); _key(r, 'flut2', f, amp*noise.noise(Vector((f*.43, 9.2, 0))))
def _snap(r, T, end=60):
    for u, v in ((-1, 0), (1, .82), (2, 1.09), (4, .95), (6, 1.02), (9, 1.0)): _key(r, 'tight', T+u, v)
    for u, v in ((-1, 0), (1, .9), (2, 1.45), (4, .75), (6, 1.1), (10, 1.0)): _key(r, 'sink', T+u, v)
    for u, v in ((0, 0), (1, 1)): _key(r, 'lock', T+u, v)
    for u in range(0, end+1):
        _key(r, 'flut1', T+u, (1.3*math.exp(-u/5)*math.cos(u*1.9) if u > 1 else 0)+.05*noise.noise(Vector(((T+u)*.31, 1.7, 0))))
        _key(r, 'flut2', T+u, (.8*math.exp(-u/6.5)*math.sin(u*2.4) if u > 1 else 0)+.05*noise.noise(Vector(((T+u)*.43, 9.2, 0))))
def tug(r, T, start=None):
    """render script"""
    s = start or T-40; _key(r, 'plug', s, 1); _key(r, 'tight', s, 0); _key(r, 'sink', s, 0); _road(r, s, T-1); _snap(r, T)
def buckle_up(r, T, lead=16):
    """render script"""
    s = T-lead; _key(r, 'tight', s, 0); _key(r, 'sink', s, 0); _road(r, s-40, T+4)
    for f, v in ((s, 0), (s+int(lead*.45), .33), (T-3, .64), (T-2, .667), (T, 1)): _key(r, 'plug', f, v)
    for f, v in ((T-1, 0), (T, .7), (T+2, -.15), (T+4, 0)): _key(r, 'sink', f, v)
    for f, v in ((T-2, 0), (T-1, .8), (T, 0)): _key(r, 'press', f, v)
    _snap(r, T+5)
