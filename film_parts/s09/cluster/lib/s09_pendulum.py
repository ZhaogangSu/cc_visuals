"""render script"""
import math

MOUNT = (0.0, -0.5207, 1.41)
LENGTH = 0.118
HIT = 1.17

def swing(acc, fps=30.0, length=LENGTH, damping=0.9, hit=HIT, bounce=0.35, start=(0.0, 0.0), kick=None, substeps=16):
    """render script"""
    ux, uy = math.sin(start[1])*-math.cos(start[0]), math.sin(start[0])
    u = [ux, uy, -math.sqrt(max(0.0, 1-ux*ux-uy*uy))]; v = [0.0, 0.0, 0.0]
    dt = 1.0/(fps*substeps); out = []; hits = []; lim = math.cos(hit); g = 9.81
    for i, a in enumerate(acc):
        ax, ay = (a[0], a[1]) if hasattr(a, '__len__') else (a, 0.0)
        c = damping(i) if callable(damping) else damping
        if kick and i in kick: v[0] += kick[i][0]/length; v[1] += kick[i][1]/length
        for _ in range(substeps):
            F = (-ax/length, -ay/length, -g/length); d = sum(F[k]*u[k] for k in range(3))
            for k in range(3): v[k] += (F[k]-d*u[k]-c*v[k])*dt
            d = sum(v[k]*u[k] for k in range(3)); v = [v[k]-d*u[k] for k in range(3)]
            u = [u[k]+v[k]*dt for k in range(3)]; n = math.sqrt(sum(x*x for x in u)); u = [x/n for x in u]
            if -u[2] < lim:
                h = math.hypot(u[0], u[1]) or 1e-9; s = math.sin(hit)
                u = [u[0]/h*s, u[1]/h*s, -lim]
                t = (u[0]/s*lim, u[1]/s*lim, s); vo = sum(v[k]*t[k] for k in range(3))
                if vo > 0:
                    if vo*length > .04: hits.append((i, vo*length, 1 if u[0] >= 0 else -1))
                    v = [v[k]-(1+bounce)*vo*t[k] for k in range(3)]
        out.append((math.asin(max(-1.0, min(1.0, u[1]))), math.atan2(-u[0], -u[2])))
    return out, hits

def spin(f, fps=30.0, amp=0.55, period=5.2, seed=0.0):
    """render script"""
    t = f/fps
    return amp*(.72*math.sin(2*math.pi*t/period+seed)+.28*math.sin(2*math.pi*t/(period*.41)+1.7*seed+.6))

def _linear(o, path):
    ad = o.animation_data
    for ly in ad.action.layers:
        for st in ly.strips:
            for b in st.channelbags:
                for fc in b.fcurves:
                    if fc.data_path == path:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'

def bake(pivot, angles, frame0=1):
    pivot.rotation_mode = 'XYZ'
    for i, (rx, ry) in enumerate(angles):
        pivot.rotation_euler = (rx, ry, 0); pivot.keyframe_insert('rotation_euler', frame=frame0+i)
    _linear(pivot, 'rotation_euler')

def bake_spin(obj, frames, frame0=1, base=0.0, extra=None, **kw):
    """render script"""
    obj.rotation_mode = 'XYZ'
    for f in range(frame0, frame0+frames):
        obj.rotation_euler = (0, 0, base+spin(f, **kw)+(extra(f) if extra else 0)); obj.keyframe_insert('rotation_euler', frame=f)
    _linear(obj, 'rotation_euler')

def knock(hits, f, decay=6.0):
    """render script"""
    a = b = 0.0
    for i, v, s in hits:
        if f >= i:
            t = f-i; k = s*min(1.0, v/1.2)
            a += .055*k*math.exp(-t/decay)*math.cos(1.9*t); b += .03*k*math.exp(-t/60.0)
    return a, b

def aim(mirror, eye, target, glass=(0.0, 0.0197, -0.002)):
    """render script"""
    from mathutils import Vector, Matrix
    root = mirror.parent; M = root.matrix_basis.inverted() if root else Matrix.Identity(4)
    e = M @ Vector(eye); t = M @ Vector(target); q = None
    c = Vector(mirror.location)
    for _ in range(6):
        n = ((e-c).normalized()+(t-c).normalized()).normalized()
        x = n.cross(Vector((0, 0, 1))).normalized(); z = x.cross(n)
        R = Matrix((x, n, z)).transposed(); q = R.to_quaternion(); c = Vector(mirror.location)+R @ Vector(glass)
    mirror.rotation_mode = 'QUATERNION'; mirror.rotation_quaternion = q
    return q
