"""render script"""
import math
import numpy as np
from mathutils import Vector, noise
FPS = 30

MODES = [(0, 3.83, 5.1, .40), (0, 7.02, 7.3, .30), (0, 13.32, 10.7, .26), (2, 9.97, 9.1, .32), (3, 11.35, 11.9, .28), (5, 10.52, 8.3, .22), (7, 12.93, 12.7, .20), (4, 15.96, 13.6, .18), (0, 22.76, 14.3, .11), (6, 22.22, 13.1, .12), (9, 22.63, 14.7, .11)]
_tau = np.linspace(0, np.pi, 160)
def jm(m, x): return np.cos(m*_tau-np.multiply.outer(np.asarray(x, float), np.sin(_tau))).mean(-1)
def add(o, R, modes=MODES, scale=1.):
    """render script"""
    if o.data.shape_keys: raise ValueError(o.name+' already has shape keys')
    n = len(o.data.vertices); P = np.empty(n*3); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); q = np.minimum(1, np.hypot(P[:, 0], P[:, 1])/R); a = np.arctan2(P[:, 1], P[:, 0])
    o.shape_key_add(name='flat', from_mix=False)
    for m, kz, hz, mm in modes:
        w = jm(m, kz*q); w = w/np.abs(w).max()*np.cos(m*(a+.4*m)); Q = P.copy(); Q[:, 2] += w*.001*mm*scale
        k = o.shape_key_add(name=f'wave_{m}_{kz}', from_mix=False); k.slider_min, k.slider_max = -10, 10; k.value = 0; k.points.foreach_set('co', Q.reshape(-1).astype(np.float32))
    o['ripple_modes'] = [list(map(float, m)) for m in modes]; return o
def excite(o, amp, frames, seed=0.):
    """render script"""
    kb = o.data.shape_keys.key_blocks
    for f in frames:
        t = (f-1)/FPS; am = amp(t)
        for j, (m, kz, hz, mm) in enumerate(o['ripple_modes']):
            k = kb[j+1]; k.value = am*math.sin(2*math.pi*hz*t+j*1.9+seed)*(1+.6*noise.noise(Vector((t*3.1, j*4.7+seed, 0)))); k.keyframe_insert('value', frame=f)
