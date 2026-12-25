"""render script"""
import bpy, sys, os, math, time, re, traceback
import numpy as np
from collections import defaultdict, Counter
from mathutils import Vector, Matrix
T0 = time.time(); S = bpy.context.scene; STEP = int(os.environ.get('CHK_STEP', 15)); BUDGET = float(os.environ.get('CHK_BUDGET', 80))
OUT = []; left = lambda: BUDGET-(time.time()-T0); SKIPPED = []
def say(x=''): OUT.append(x)
def section(title, rows, n=10):
    say(f'【{title}】'+('没查出问题' if not rows else ''))
    for r in rows[:n if len(rows) <= n else n-1]: say('  · '+r)
    if len(rows) > n: say(f'  · ……另有 {len(rows)-n+1} 条同类')
def runs(fs, gap=1):
    """render script"""
    fs = sorted(set(fs)); o = []
    for f in fs:
        if o and f-o[-1][1] <= gap: o[-1][1] = f
        else: o.append([f, f])
    s = [f'{a}' if a == b else f'{a}–{b}' for a, b in o]; return '、'.join(s[:4])+(f' 等{len(s)}段' if len(s) > 4 else '')
base = lambda n: re.sub(r'\.\d{3,}$', '', n)
def dist(d): return f'{d*1000:.0f}毫米' if d < .1 else f'{d*100:.0f}厘米' if d < 1 else f'{d:.1f}米'

def animated(idb, path):
    ad = idb.animation_data
    if not ad: return False
    if any(d.data_path == path for d in ad.drivers): return True
    a = ad.action
    if not a: return False
    try: return any(c.data_path == path for la in a.layers for st in la.strips for cb in st.channelbags for c in cb.fcurves)
    except Exception: return True
def attempt(fn):
    try: fn()
    except Exception: pass
def sync():
    for c in bpy.data.collections: attempt(lambda: setattr(c, 'hide_viewport', c.hide_render))
    def lc(l):
        attempt(lambda: setattr(l, 'hide_viewport', False))
        for k in l.children: lc(k)
    lc(bpy.context.view_layer.layer_collection)
    for o in S.objects:
        attempt(lambda: setattr(o, 'hide_viewport', False if animated(o, 'hide_render') else o.hide_render))
        attempt(lambda: o.hide_set(False))
        attempt(lambda: setattr(o, 'show_instancer_for_viewport', o.show_instancer_for_render))
        for m in o.modifiers:
            if m.type == 'SUBSURF': attempt(lambda: setattr(m, 'levels', min(m.render_levels, 2)))
MODS = []
def mods(on):
    if not MODS:
        for o in S.objects:
            for m in o.modifiers:
                if m.type not in ('NODES', 'ARMATURE', 'PARTICLE_SYSTEM'): MODS.append((m, m.show_render))
    for m, r in MODS: attempt(lambda: setattr(m, 'show_viewport', on and r))

def walk(nt, seen=None):
    seen = seen if seen is not None else set()
    if not nt or nt in seen: return
    seen.add(nt)
    for n in nt.nodes:
        if n.mute: continue
        yield n
        if n.type == 'GROUP' and n.node_tree and not n.node_tree.name.startswith('LOOK'): yield from walk(n.node_tree, seen)
def live(nt):
    """render script"""
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output] or [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
    st = out[:1]; ok = set()
    while st:
        n = st.pop()
        if n in ok: continue
        ok.add(n); st += [l.from_node for i in n.inputs for l in i.links]
    return out[0] if out else None, ok
_mat = {}
def minfo(m):
    if m is None: return {'see': False, 'detail': 'none', 'imgs': []}
    if m.name in _mat: return _mat[m.name]
    r = {'see': False, 'detail': 'own', 'imgs': []}; _mat[m.name] = r; nt = m.node_tree
    if not nt: r['detail'] = 'none'; return r
    out, ok = live(nt)
    if not out or not out.inputs['Surface'].is_linked: r['see'] = True; return r
    N = [x for n in ok for x in ([n]+(list(walk(n.node_tree)) if n.type == 'GROUP' and n.node_tree and not n.node_tree.name.startswith('LOOK') else []))]
    ty = {n.type for n in N}; pr = [n for n in N if n.type == 'BSDF_PRINCIPLED']
    solid = ty & {'BSDF_DIFFUSE', 'BSDF_GLOSSY', 'SUBSURFACE_SCATTERING', 'BSDF_SHEEN', 'BSDF_METALLIC', 'BSDF_HAIR_PRINCIPLED'}
    def clear(b):
        i = b.inputs; t, a = i['Transmission Weight'], i['Alpha']
        return (not t.is_linked and t.default_value > .5) or (not a.is_linked and a.default_value < .5)
    if pr: r['see'] = all(clear(b) for b in pr) and not solid
    elif not solid: r['see'] = bool(ty & {'BSDF_TRANSPARENT', 'BSDF_GLASS', 'BSDF_REFRACTION'})
    if not pr and not solid: r['detail'] = 'emit'
    elif not r['see']:
        look = lambda s: s.is_linked and all(l.from_node.name.startswith('LOOK') or l.from_node.type == 'GROUP' and l.from_node.node_tree and l.from_node.node_tree.name.startswith('LOOK') for l in s.links)
        rough = [b.inputs['Roughness'] for b in N if 'Roughness' in b.inputs and b.type.startswith('BSDF')]
        own = any(s.is_linked and not look(s) for s in rough) or any(n.type in ('BUMP', 'NORMAL_MAP') and not n.name.startswith('LOOK') and not look(n.inputs.get('Height') or n.inputs[-1]) for n in N) or (out.inputs['Displacement'].is_linked)
        if not own: r['detail'] = 'look' if any(n.name.startswith('LOOK') for n in nt.nodes) else 'none'
    for n in N:
        if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > 8:
            k, sc, s = 'UV', 1., n.inputs['Vector']; uvn = ''
            for _ in range(8):
                if not s.is_linked: break
                l = s.links[0]; p = l.from_node
                if p.type == 'MAPPING':
                    q = p.inputs['Scale']; v = q.default_value; sc *= max(1e-6, abs(v[0]*v[1]))**.5 if not q.is_linked else 1; s = p.inputs['Vector']; k = 'GEN' if not s.is_linked else k
                elif p.type == 'TEX_COORD': k = {'UV': 'UV', 'Object': 'OBJ', 'Generated': 'GEN'}.get(l.from_socket.name, '?'); break
                elif p.type == 'UVMAP': uvn = p.uv_map; break
                elif p.type == 'NEW_GEOMETRY': k = 'WORLD' if l.from_socket.name == 'Position' else '?'; break
                elif p.type == 'REROUTE': s = p.inputs[0]
                elif p.type in ('VECT_MATH', 'MIX') and any(i.is_linked for i in p.inputs):
                    if p.type == 'VECT_MATH' and p.operation == 'SCALE' and not p.inputs['Scale'].is_linked: sc *= abs(p.inputs['Scale'].default_value)
                    if p.type == 'VECT_MATH' and p.operation == 'MULTIPLY' and not p.inputs[1].is_linked: v = p.inputs[1].default_value; sc *= max(1e-6, abs(v[0]*v[1]))**.5
                    s = next(i for i in p.inputs if i.is_linked)
                else: k = '?'; break
            r['imgs'].append((k, sc, n.image.size[0], n.image.size[1], uvn, n.image.name))
    return r

class Rays:
    def __init__(s): s.dg = bpy.context.evaluated_depsgraph_get(); s.ev = {}
    def e(s, o):
        k = o.name_full
        if k not in s.ev: s.ev[k] = o.evaluated_get(s.dg)
        return s.ev[k]
    def material(s, o, idx):
        e = s.e(o); me = e.data
        try:
            if isinstance(me, bpy.types.Mesh) and 0 <= idx < len(me.polygons):
                i = me.polygons[idx].material_index
                return (e.material_slots[i].material if i < len(e.material_slots) else None) or (me.materials[i] if i < len(me.materials) else None)
            return e.material_slots[0].material if e.material_slots else None
        except Exception: return None
    def cast(s, p, d, far=5000., camera=True, shadow=False):
        """render script"""
        o0 = p.copy(); gone = 0.
        for _ in range(24):
            ok, loc, no, idx, ob, mx = S.ray_cast(s.dg, o0, d, distance=far-gone)
            if not ok: return None
            t = (loc-p).dot(d); e = s.e(ob)
            skip = e.hide_render or ob.display_type == 'BOUNDS' and e.hide_render or (camera and not e.visible_camera) or (shadow and not e.visible_shadow)
            if not skip:
                m = s.material(ob, idx)
                if not minfo(m)['see']: return t, loc.copy(), no.copy(), idx, ob, mx.copy(), m
            gone = t+max(1e-4, t*2e-6); o0 = p+d*gone
            if gone >= far: return None
        return None

def cam_state(cam, dg):
    e = cam.evaluated_get(dg); m = e.matrix_world.copy(); c = e.data; fr = c.view_frame(scene=S); z = -fr[0].z or 1
    x0, x1 = min(v.x for v in fr)/z, max(v.x for v in fr)/z; y0, y1 = min(v.y for v in fr)/z, max(v.y for v in fr)/z; d = c.dof
    fo = d.focus_distance
    if d.focus_object: fo = -(m.inverted() @ d.focus_object.evaluated_get(dg).matrix_world.translation).z
    return dict(cam=cam.name, m=m, p=m.translation.copy(), q=m.to_quaternion(), lens=c.lens, box=(x0, x1, y0, y1), dof=d.use_dof, fo=fo, N=d.aperture_fstop, sw=c.sensor_width, clip=c.clip_start, exp=S.view_settings.exposure)
def coc(c, z, W=1920):
    """render script"""
    if not c['dof'] or c['N'] <= 0: return 0.
    f = c['lens']/1000; s_ = max(c['fo'], f*1.01); z = max(z, 1e-3); return f*f/(c['N']*(s_-f))*abs(z-s_)/z*1000/c['sw']*W
def dof_range(c, px=2.):
    f = c['lens']/1000; s_ = max(c['fo'], f*1.01); k = px*c['sw']/1000/1920*c['N']*(s_-f)/(f*f)
    return s_/(1+k), (s_/(1-k) if k < 1 else math.inf)

class Moving:
    """render script"""
    def __init__(s):
        s.k = {}
        s.obs = [o for o in S.objects if o.type in ('MESH', 'CURVE', 'FONT', 'SURFACE') and s.mv(o)]
    def mv(s, o):
        if o.name not in s.k:
            ad = o.animation_data; s.k[o.name] = bool(ad and (ad.action or ad.drivers or len(ad.nla_tracks)) or len(o.constraints) or (o.parent and s.mv(o.parent)))
        return s.k[o.name]

def pass1():
    F = list(range(S.frame_start, S.frame_end+1)); C = {}; mv = Moving(); P = {o.name: {} for o in mv.obs}
    ctr = {o.name: sum((Vector(b) for b in o.bound_box), Vector())/8 for o in mv.obs}
    for f in F:
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        if S.camera: C[f] = cam_state(S.camera, dg)
        for o in mv.obs:
            e = o.evaluated_get(dg)
            if not e.hide_render: P[o.name][f] = e.matrix_world.copy()
        if left() < BUDGET*.45: SKIPPED.append(f'逐帧只走到第{f}帧'); break
    return C, P, ctr, mv

def camera_rows(C):
    rows = []; F = sorted(C); FPS = S.render.fps/S.render.fps_base; n = len(F); summ = {}
    if n < 3: return ['帧数太少，没查运动'], {}
    v = [None]*n; w = np.zeros(n); V = [Vector()]*n; W = [Vector()]*n
    for i in range(1, n):
        a, b = C[F[i-1]], C[F[i]]
        if a['cam'] != b['cam']: rows.append(f'第{F[i]}帧换了相机（{a["cam"]}→{b["cam"]}），当切镜，不算跳'); V[i] = None; continue
        V[i] = (b['p']-a['p'])*FPS; q = b['q'] @ a['q'].inverted(); q = -q if q.w < 0 else q; ax, an = q.to_axis_angle(); W[i] = ax*math.degrees(an)*FPS
    sp = np.array([x.length if x is not None else 0 for x in V[1:]]); an = np.array([x.length for x in W[1:]]); G = F[1:]
    ac = np.array([0]+[(V[i]-V[i-1]).length*FPS if V[i] is not None and V[i-1] is not None else 0 for i in range(2, n)])
    hf = [math.degrees(math.atan(C[f]['box'][1])-math.atan(C[f]['box'][0])) for f in G]; sweep = an/np.array(hf)

    def odd(x, vec, floor, name, unit):
        hit = []
        for i in range(2, len(vec)-2):
            q = vec[i-2:i]+vec[i+1:i+3]
            if vec[i] is None or any(k is None for k in q): continue
            med = Vector([float(np.median([k[a] for k in q])) for a in range(3)]); dv = (vec[i]-med).length
            if dv > max(floor, 1.0*med.length): hit.append((dv, G[i-1] if len(vec) == n else G[i]))
        if hit: rows.append(f'{name}有单帧跳动：第{runs([h[1] for h in hit])}帧，最大一下突变{max(hit)[0]:.2f}{unit}')
        st = []; hit_f = {h[1] for h in hit}
        for i in range(5, len(x)-5):
            a, b = x[i-4:i].mean(), x[i+1:i+5].mean(); far = max(abs(a-b), 0)
            if far > floor*3 and min(a, b) < .2*max(a, b) and not (hit_f & set(G[i-5:i+5])): st.append((far, G[i], a > b))
        for stop in (True, False):
            q = [s for s in st if s[2] == stop]
            if q: rows.append(f'{name}{"急停" if stop else "突然起动"}：第{runs([s[1] for s in q], 3)}帧附近，4帧里差了{max(q)[0]:.2f}{unit}')
    odd(sp, V, .12, '机位', '米/秒'); odd(an, W, 6., '转向', '度/秒')
    still = [G[i] for i in range(len(G)) if sp[i] < .0006 and an[i] < .02]; k = []
    for f in still:
        if k and f == k[-1][1]+1: k[-1][1] = f
        else: k.append([f, f])
    bad = [(a, b) for a, b in k if b-a+1 > 10]
    if bad: rows.append('完全静止：'+'、'.join(f'第{a}–{b}帧' for a, b in bad[:4]))
    fast = [G[i] for i in range(len(G)) if sweep[i] > .9]
    if fast: rows.append(f'甩得太快看不清：第{runs(fast,3)}帧，最快每秒扫过{sweep.max():.1f}个画面宽')
    le = np.array([C[f]['lens'] for f in F]); dl = np.abs(np.diff(le))*FPS/le[1:]
    if len(dl) and dl.max() > .6: rows.append(f'焦距变得太猛：第{G[int(dl.argmax())]}帧附近每秒变{dl.max()*100:.0f}%')
    if le.min() < 39.5: rows.append(f'焦距低于规定的40毫米：第{runs([f for f in F if C[f]["lens"]<39.5],2)}帧，最短{le.min():.0f}毫米')
    if le.max() > 101: rows.append(f'焦距超过100毫米：最长{le.max():.0f}毫米')
    fo = [C[f]['fo'] for f in F]; jf = [F[i] for i in range(1, n) if abs(1/max(fo[i], .01)-1/max(fo[i-1], .01)) > .12*max(1/max(fo[i], .01), .1) and C[F[i]]['cam'] == C[F[i-1]]['cam']]
    if jf and C[F[0]]['dof']: rows.append(f'对焦距离单帧跳：第{runs(jf,2)}帧')
    if not C[F[0]]['dof']: rows.append('景深没开')
    summ = dict(sp=(sp.mean(), sp.max(), G[int(sp.argmax())]), ac=(ac.max(), G[int(ac.argmax())]), an=(an.mean(), an.max(), G[int(an.argmax())]), le=(le.min(), le.max()), sweep=sweep.max(),
        z=(min(C[f]['p'].z for f in F), max(C[f]['p'].z for f in F)), path=float(sp.sum()/FPS))
    return rows, summ

def move_rows(P, ctr):
    rows = []; FPS = S.render.fps
    J = defaultdict(list)
    for n, M in P.items():
        fs = sorted(M); r = max(S.objects[n].dimensions) if n in S.objects else 0
        if len(fs) < 6: continue
        X = [M[f] @ ctr[n] for f in fs]; d = [(b-a).length if g-f == 1 else None for a, b, f, g in zip(X, X[1:], fs, fs[1:])]
        for i in range(len(d)):
            if d[i] is None or d[i] < max(.04, .1*r): continue
            q = [x for j, x in enumerate(d[max(0, i-3):i+4], max(0, i-3)) if j != i and x is not None]
            if len(q) >= 3 and d[i] > 5*(float(np.median(q))+.004): J[n].append((d[i], fs[i+1]))
    groups = defaultdict(list)
    for n, l in J.items():
        o = S.objects.get(n)
        while o and o.parent: o = o.parent
        m = max(l); groups[(o.name if o else n, m[1])].append((m[0], n, [x[1] for x in l]))
    for (root, f), l in sorted(groups.items(), key=lambda x: -max(y[0] for y in x[1])):
        m = max(l); rows.append(f'“{m[1]}”{"等%d件"%len(l) if len(l)>1 else ""} 第{runs(m[2])}帧瞬移{dist(m[0])}（会拉丝）')
    return rows

NX, NY = 32, 18
def instances(dg):
    """render script"""
    L = []
    for i in dg.object_instances:
        o = i.object
        if o.type not in ('MESH', 'CURVE', 'FONT', 'SURFACE') or not i.show_self or o.hide_render or not o.visible_camera or o.name.startswith('LOOK_HAZE'): continue
        if i.is_instance and i.parent and i.parent.hide_render: continue
        sl = [s.material for s in o.material_slots]
        if sl and all(minfo(m)['see'] for m in sl if m) and any(sl): continue
        m = i.matrix_world.copy(); b = np.array([m @ Vector(c) for c in o.bound_box]); L.append((o.original, m, i.is_instance, b.min(0), b.max(0)))
    return L

class Acc: pass
def pass2(C, P, A):
    F = sorted(C); fs = F[::STEP]
    if F[-1]-fs[-1] > STEP//2: fs.append(F[-1])
    A.sky = {}; A.share = defaultdict(list); A.near = {}; A.close = defaultdict(list); A.inside = defaultdict(list); A.cross = []; A.focus = []; A.poly = {}; A.tex = {}; A.mats = {}; A.light = []; A.low = []; A.seen = {}; A.fs = []; A.hitobj = defaultdict(int); A.emit = defaultdict(int)
    for k, f in enumerate(fs):
        if left() < BUDGET*.22: SKIPPED.append(f'构图只查到第{fs[k-1]}帧'); break
        S.frame_set(f); R = Rays(); c = cam_state(S.camera, R.dg); A.fs.append(f); I = instances(R.dg)
        x0, x1, y0, y1 = c['box']; rot = c['m'].to_3x3().normalized(); fpx = 1920/(x1-x0); H = []; miss = 0
        for j in range(NY):
            for i in range(NX):
                dl = Vector((x0+(x1-x0)*(i+.5)/NX, y0+(y1-y0)*(j+.5)/NY, -1)); L_ = dl.length; h = R.cast(c['p'], (rot @ dl)/L_)
                if h is None: miss += 1; H.append(None); continue
                z = h[0]/L_; H.append((i, j, z, *h))
        T_ = NX*NY; hits = [h for h in H if h]; bg = miss+sum(h[2] > 200 for h in hits); A.sky[f] = bg/T_

        cnt = defaultdict(list)
        for h in hits: cnt[base(h[7].name)].append(h[2])
        for n, z in cnt.items(): A.share[n].append((len(z)/T_, float(np.mean(z)), f)); A.hitobj[n] += len(z)

        mid = [h[2] for h in hits if .34*NX <= h[0]+.5 <= .66*NX and .3*NY <= h[1]+.5 <= .7*NY]; bl = [coc(c, h[2]) for h in hits]
        A.focus.append((f, c['fo'], float(np.median(mid)) if mid else None, float(np.median([coc(c, z) for z in mid])) if mid else None, sum(b < 3.5 for b in bl)/T_, *dof_range(c), float(np.mean(bl)) if bl else 0, c['N']))

        subj = sorted(hits, key=lambda h: coc(c, h[2])+ (abs(h[0]+.5-NX/2)/NX+abs(h[1]+.5-NY/2)/NY)*25)[:24]
        sn = Counter(base(h[7].name) for h in subj).most_common(1); sname = sn[0][0] if sn else ''
        if sname:
            js = [h[1] for h in hits if base(h[7].name) == sname]; low = sum(j < NY*.2 for j in js); A.low.append((f, sname, low/max(1, len(js)), low/(NX*4), len(js)/T_))

        for h in hits:
            i, j, z, t, loc, no, idx, ob, mx, mat = h
            inf = minfo(mat); e = R.e(ob); me = e.data; blur = max(1., coc(c, z)/3)
            if inf['detail'] == 'emit' and mat: A.emit[mat.name] += 1
            if z > 1.5: continue
            nm = base(ob.name); A.near[ob.name] = min(z, A.near.get(ob.name, 9)); mn = mat.name if mat else '（没有材质：'+nm+'）'
            if inf['detail'] in ('none', 'look'): q = A.mats.setdefault(mn, [0, 9, inf['detail'], f]); q[0] += 1; q[1] = min(q[1], z)
            if not isinstance(me, bpy.types.Mesh) or not 0 <= idx < len(me.polygons): continue
            p = me.polygons[idx]; sc = abs(mx.to_3x3().determinant())**(1/3) or 1; ar = p.area*sc*sc
            if ar <= 0: continue
            side = math.sqrt(ar)*fpx/z/blur; cosv = abs((mx.to_3x3().inverted_safe().transposed() @ p.normal).normalized().dot((loc-c['p']).normalized()))
            fold = 0.
            if p.use_smooth:
                try: fold = max(math.degrees(p.normal.angle(me.vertices[v].normal, 0)) for v in p.vertices)
                except Exception: pass
            A.poly.setdefault(nm, []).append((side*math.sqrt(max(cosv, .05)), fold, z, f, len(me.polygons)))
            best = None
            for kd, s_, w_, h_, uvn, img in inf['imgs']:
                if kd == 'UV':
                    try: uv = (me.uv_layers.get(uvn) if uvn else None) or next((u for u in me.uv_layers if u.active_render), None) or (me.uv_layers[0] if len(me.uv_layers) else None)
                    except Exception: uv = None
                    if not uv: continue
                    q = [uv.uv[l].vector for l in p.loop_indices]; ua = abs(sum(a.x*b.y-b.x*a.y for a, b in zip(q, q[1:]+q[:1])))/2
                    if ua < 1e-12: continue
                    den = math.sqrt(ua*w_*h_/ar)*s_
                elif kd == 'OBJ': den = math.sqrt(w_*h_)*s_/sc
                elif kd == 'WORLD': den = math.sqrt(w_*h_)*s_
                elif kd == 'GEN': d_ = sorted(e.dimensions); den = math.sqrt(w_*h_)*s_/max(math.sqrt(max(d_[1]*d_[2], 1e-9)), 1e-4)
                else: best = None; break
                q = den*z/fpx*blur
                if best is None or q > best[0]: best = (q, img, w_)
            if best: A.tex.setdefault((nm, best[1]), []).append((best[0], best[2], z, f))

        lo_, hi_ = f-STEP//2, f+STEP-STEP//2; seg = [g for g in F if lo_ <= g < hi_]
        for ob, m, inst, bmin, bmax in I:
            mvd = not inst and P.get(ob.name); e = R.e(ob)
            for g in seg:
                p = C[g]['p']; M = mvd.get(g) if mvd else m
                if M is None: continue
                if not mvd:
                    a = np.array(p); dd = np.maximum(np.maximum(bmin-a, a-bmax), 0)
                    if (dd > .12).any(): continue
                try:
                    l = M.inverted_safe() @ p; sc = abs(M.to_3x3().determinant())**(1/3) or 1
                    bb = e.bound_box; q = max(max(min(v[a] for v in bb)-l[a], l[a]-max(v[a] for v in bb)) for a in range(3))*sc
                    if q > .12: continue
                    ok, co, no, ix = e.closest_point_on_mesh(l, distance=.12/sc)
                    if ok and not minfo(R.material(ob, ix))['see']:
                        d = (M @ co-p).length; A.close[g].append((d, ob.name))
                except Exception: pass

        for g in seg[::5] or [f]:
            p = C[g]['p']; bk = Counter(); D = [Vector(v).normalized() for v in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,1,1),(-1,1,1),(1,-1,1),(1,1,-1),(-1,-1,1),(-1,1,-1),(1,-1,-1),(-1,-1,-1))]
            for d in D:
                h = R.cast(p+Vector((3e-5, 2e-5, 1e-5)), d, 60)
                if not h: break
                if h[2].dot(d) > 0: bk[h[4].name] += 1
            if bk and bk.most_common(1)[0][1] >= 13: A.inside[bk.most_common(1)[0][0]].append(g)

        for g in seg:
            if g+1 in C and C[g]['cam'] == C[g+1]['cam']:
                a, b = C[g]['p'], C[g+1]['p']; L_ = (b-a).length
                if L_ < 1e-6: continue
                h = R.cast(a, (b-a)/L_, L_)
                if h: A.cross.append((g, h[4].name))
        A.light.append(light_at(f, c, subj, R)); A.last = (R, I)
        for ob in {h[7] for h in hits if h[2] < 3.5}:
            z = min(h[2] for h in hits if h[7] == ob)
            if ob.name not in A.seen or z < A.seen[ob.name][0]: A.seen[ob.name] = (z, f)

def light_at(f, c, subj, R):
    """render script"""
    E = {}; pts = subj[::3]
    if not pts: return f, []
    view = (c['p']-sum((h[4] for h in pts), Vector())/len(pts)).normalized()
    for i in R.dg.object_instances:
        o = i.object
        if o.type != 'LIGHT' or o.hide_render or not i.show_self: continue
        l = o.data; P = l.energy*2**getattr(l, 'exposure', 0)
        if P <= 0: continue
        col = np.array(l.color)*(np.array(l.temperature_color) if getattr(l, 'use_temperature', False) else 1); lum = float(col @ (.2126, .7152, .0722)); m = i.matrix_world; ax = -(m.to_3x3() @ Vector((0, 0, 1))).normalized(); tot = 0.; ang = 0.; LP = m.translation.copy(); lit = 0
        for h in pts:
            p, n = h[4], h[5]
            if n.dot(c['p']-p) < 0: n = -n
            if l.type == 'SUN': d = -ax; D = 1e3; e = P
            else:
                v = LP-p; D = max(v.length, .02); d = v/D
                if l.type == 'AREA':
                    A_ = l.size*(l.size if l.shape in ('SQUARE', 'DISK') else l.size_y)*(math.pi/4 if l.shape in ('DISK', 'ELLIPSE') else 1)*abs(m.to_3x3().determinant())**(2/3); e = P/math.pi*max(0, -d.dot(ax))/(D*D+A_/math.pi)*(A_ if not getattr(l, 'normalize', True) else 1)
                else:
                    e = P/(4*math.pi*D*D)
                    if l.type == 'SPOT':
                        x = math.acos(max(-1, min(1, -d.dot(ax)))); h_ = l.spot_size/2
                        if x >= h_: continue
                        e *= min(1, (h_-x)/max(1e-3, h_*l.spot_blend)) if l.spot_blend > 0 else 1
            e *= max(0, n.dot(d))*lum
            if e <= 1e-7: continue
            if l.use_shadow and R.cast(p+n*.004+d*.002, d, D-.03 if D > .05 else .01, camera=False, shadow=True): continue
            tot += e; lit += 1; ang += e*math.degrees(d.angle(view, 0))
        if tot > 0: k = base(o.name); q = E.setdefault(k, [0, 0, 0, 0]); q[0] += tot/len(pts); q[1] += ang/len(pts); q[2] = max(q[2], lit/len(pts)); q[3] = math.log2(max(col[0], 1e-3)/max(col[2], 1e-3))
    return f, sorted(((v[0], n, v[1]/v[0], v[2], v[3]) for n, v in E.items()), reverse=True)

def near_rows(A, C):
    rows = []; F = sorted(C); by = defaultdict(list)
    for g, l in A.close.items():
        d, n = min(l)
        if d < max(.02, C[g]['clip']): by[n].append((d, g))
    for n, l in sorted(by.items(), key=lambda x: min(x[1])): rows.append(f'机位贴得太近：第{runs([g for _,g in l],2)}帧离“{n}”只有{dist(min(l)[0])}')
    for n, l in A.inside.items(): rows.append(f'机位在“{n}”里面：第{runs(l,STEP)}帧')
    cr = defaultdict(list)
    for g, n in A.cross: cr[n].append(g)
    for n, l in cr.items(): rows.append(f'机位穿过了“{n}”的面：第{runs(l,2)}帧')
    return rows
def focus_rows(A):
    rows = []
    bad = [x for x in A.focus if x[4] < .02]
    if bad: b = min(bad, key=lambda x: x[4]); rows.append(f'整张画面没有一处是清楚的：第{runs([x[0] for x in bad],STEP)}帧（第{b[0]}帧对焦{dist(b[1])}，画面中间的东西在{dist(b[2]) if b[2] else "无穷远"}）')
    off = [x for x in A.focus if x[3] and x[3] > 8 and x not in bad]
    if off: b = max(off, key=lambda x: x[3]); rows.append(f'焦点不在画面中间那样东西上：第{runs([x[0] for x in off],STEP)}帧（最重第{b[0]}帧：对焦{dist(b[1])}，中间的东西在{dist(b[2])}，糊{b[3]:.0f}像素；要是故意虚就不用管）')
    deep = [x for x in A.focus if x[7] < 1.2]
    if len(deep) > len(A.focus)*.5: rows.append(f'几乎没有虚实，全都清楚：第{runs([x[0] for x in deep],STEP)}帧，平均只糊{np.mean([x[7] for x in deep]):.1f}像素（光圈 f/{deep[0][8]:.1f}）')
    return rows
def comp_rows(A):
    n = len(A.fs); tot = sorted(((sum(x[0] for x in l)/n, k, l) for k, l in A.share.items()), reverse=True); rows = []
    e = [f for f, s in A.sky.items() if s > .7]
    if e: rows.append(f'画面空：第{runs(e,STEP)}帧，天空或200米外的背景占到{max(A.sky.values())*100:.0f}%')
    one = defaultdict(list)
    for k, l in A.share.items():
        for s, z, f in l:
            if s > .8: one[k].append((s, f, z))
    for k, l in one.items(): rows.append(f'“{k}”一样东西占满画面：第{runs([x[1] for x in l],STEP)}帧，最多{max(l)[0]*100:.0f}%，离镜头{dist(max(l)[2])}')
    top = '；'.join(f'{k} {s*100:.0f}%（{dist(float(np.average([x[1] for x in l], weights=[x[0] for x in l])))}）' for s, k, l in tot[:6]); return rows, top
def mesh_rows(A):
    r1 = []; r2 = []; r3 = []
    for n, l in A.poly.items():
        if len(l) < 4: continue
        s = np.array([x[0] for x in l]); fo = np.array([x[1] for x in l]); b = max(l); sv = (s > 28)&(fo > 7)
        if sv.sum() >= max(3, .1*len(l)): r1.append((float(s[sv].max())*len(l), f'“{n}”弯面上看得出棱：每个面约{np.median(s[sv]):.0f}像素宽、相邻折{np.median(fo[sv])*2:.0f}度，最近{dist(min(x[2] for x in l))}（全件{b[4]}个面）'))
        elif np.median(s) > 260 and len(l) >= 12: r1.append((float(np.median(s))*len(l)*.3, f'“{n}”是大平板：每个面约{np.median(s):.0f}像素宽，全件只有{b[4]}个面，最近{dist(min(x[2] for x in l))}，边角要倒角、板面要起伏'))
    for (n, img), l in A.tex.items():
        q = float(np.median([x[0] for x in l])); w = float(np.percentile([x[0] for x in l], 10))
        if len(l) >= 4 and w < .6: r2.append((len(l)/max(w, .02), f'“{n}”贴图糊：{img}（{l[0][1]}像素宽）一个屏幕像素只分到{w:.2f}个贴图像素，一般处{q:.2f}，最近{dist(min(x[2] for x in l))}'))
    for n, (c, z, k, f) in A.mats.items():
        if c >= 4: r3.append((c*(3 if k == 'none' else 1), f'材质“{n}”'+('没有凹凸、法线、粗糙度变化' if k == 'none' else '自己没有细节，只有 look.wear 那层通用脏')+f'，最近{dist(z)}，第{f}帧起'))
    g = lambda r: [x[1] for x in sorted(r, reverse=True)]; return g(r1), g(r2), g(r3)
def light_rows(A):
    rows = []; tot = defaultdict(float); info = {}; flat = []; front = defaultdict(list); dark = []; one = []; ratios = []
    for f, l in A.light:
        s = sum(x[0] for x in l)
        if s <= 1e-6: dark.append(f); continue
        for x in l: tot[x[1]] += x[0]/s; info.setdefault(x[1], []).append(x)
        if len(l) > 1: ratios.append(l[0][0]/l[1][0])
        if len(l) > 1 and l[0][0] < 2*l[1][0]: flat.append((l[0][0]/l[1][0], f, l[0][1], l[1][1]))
        for x in l:
            if x[2] < 25 and x[0] > .2*s: front[x[1]].append((x[0]/s, f, x[2]))
        big = [x[4] for x in l if x[0] > .06*s]
        if max(big)-min(big) < .5: one.append((f, np.mean(big)))
    n = max(1, len(A.light)); tp = sorted(tot.items(), key=lambda x: -x[1])[:4]
    if dark: rows.append(f'没有一盏灯照到主体（只剩发光面或环境光）：第{runs(dark,STEP)}帧')
    if flat: m = Counter((x[2], x[3]) for x in flat).most_common(1)[0][0]; rows.append(f'主次不分：第{runs([x[1] for x in flat],STEP)}帧主光不到次光的2倍（常见：“{m[0]}”对“{m[1]}”，最平{min(flat)[0]:.1f}倍）')
    for k, l in sorted(front.items(), key=lambda x: -len(x[1])): rows.append(f'“{k}”从镜头方向正面打：第{runs([x[1] for x in l],STEP)}帧，夹角{min(x[2] for x in l):.0f}度，占主体光的{max(l)[0]*100:.0f}%')
    if len(one) > n*.4: w = np.mean([x[1] for x in one]); rows.append(f'色温单一、没有冷暖相撞：第{runs([x[0] for x in one],STEP)}帧，照到主体的全是{"暖" if w>.4 else "冷" if w<-.25 else "中性"}光')
    warm = lambda v: '暖' if v > .4 else '冷' if v < -.25 else '白'
    top = '；'.join(f'{k} {v/n*100:.0f}%（{warm(np.mean([x[4] for x in info[k]]))}，与镜头夹{np.average([x[2] for x in info[k]],weights=[x[0] for x in info[k]]):.0f}度）' for k, v in tp)+(f'；主光比次光 {np.median(ratios):.1f} 倍' if ratios else '')
    em = sorted(A.emit.items(), key=lambda x: -x[1])[:3]
    if em: top += '；画面里的发光面：'+'、'.join(k for k, _ in em)+'（没算照度）'
    return rows, top

def root(o):
    while o.parent and o.parent.type != 'CAMERA': o = o.parent
    return o
def verts(e, M, cap=1500):
    me = e.data; n = len(me.vertices); a = np.empty(n*3, np.float32); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3)
    if n > cap:
        z = a @ np.array(M.to_3x3())[2]; k = np.unique(np.r_[np.argpartition(z, min(200, n-1))[:200], np.linspace(0, n-1, cap).astype(int)]); a = a[k]
    m = np.array(M); return a @ m[:3, :3].T+m[:3, 3]
def touch(A, C):
    fl = []; pn = []; byf = defaultdict(list)
    for n, (z, f) in A.seen.items(): byf[f].append((z, n))
    done = set(); pairs = set(); rootsok = set()
    order = sorted(byf, key=lambda f: -len(byf[f]))
    for k, f in enumerate(order):
        if left() < BUDGET*.06: SKIPPED.append(f'悬空和互穿只查了{k}/{len(order)}个画面'); break
        S.frame_set(f); R = Rays(); I = [x for x in instances(R.dg) if x[0].type == 'MESH']; key = {n for _, n in byf[f]}; near = [x for x in I if x[0].name in key]; cp = np.array(C[f]['p']) if f in C else None
        lim = {}
        for x in near:
            lim.setdefault(root(x[0]).name, []).append(x)
        for rn, grp in lim.items():
            if rn in rootsok or left() < BUDGET*.06: continue
            rootsok.add(rn); parts = [x for x in I if root(x[0]).name == rn] if not grp[0][2] else grp[:3]
            whole = parts[:80]; lo = np.min([x[3] for x in whole], 0); hi = np.max([x[4] for x in whole], 0)
            if (hi-lo).max() > 12 or (hi-lo).max() < .004: continue
            oth = [x for x in I if root(x[0]).name != rn and (x[3] <= hi+.012).all() and (x[4] >= lo-.012).all()]; got = False; depth = []
            for a in sorted(whole, key=lambda x: x[3][2])[:14]:
                try: Va = verts(R.e(a[0]), a[1])
                except Exception: continue
                for b in oth:
                    if not ((b[3] <= a[4]+.012).all() and (b[4] >= a[3]-.012).all()): continue
                    big = (b[4]-b[3]).max() > 12
                    for (V, t) in ((Va, b), (None, a)):
                        try:
                            if V is None:
                                V = verts(R.e(b[0]), b[1])
                            V = V[((V >= t[3]-.006)&(V <= t[4]+.006)).all(1)]
                            if len(V) > 220: V = V[np.r_[np.argpartition(V[:, 2], 60)[:60], np.linspace(0, len(V)-1, 160).astype(int)]]
                            e = R.e(t[0]); mi = t[1].inverted_safe(); m3 = t[1].to_3x3(); sc = abs(m3.determinant())**(1/3) or 1; worst = 0
                            for v in V:
                                v = Vector(v); ok, co, no, ix = e.closest_point_on_mesh(mi @ v, distance=.25/sc)
                                if not ok: continue
                                w = t[1] @ co; d = (w-v).length; s_ = (v-w).dot(m3 @ no)
                                if d < .005: got = True
                                if s_ < 0:
                                    got = True

                                    if d > max(worst, .01):
                                        l = mi @ v; u = [e.ray_cast(l, dr) for dr in (Vector((.13, .21, .97)), Vector((-.31, .92, -.24)), Vector((.95, -.2, .24)))]
                                        if all(q[0] and q[2].dot(dr) > 0 for q, dr in zip(u, (Vector((.13, .21, .97)), Vector((-.31, .92, -.24)), Vector((.95, -.2, .24))))): worst = d
                            if worst > .01: depth.append((worst, a[0].name if t is b else b[0].name, t[0].name))
                        except Exception: pass
            for d, x, y in depth:
                k_ = frozenset((base(x), base(y)))
                if k_ not in pairs: pairs.add(k_); pn.append((d, f'“{x}”扎进“{y}” {dist(d)}（第{f}帧）'))
            if not got:
                a = min(whole, key=lambda x: x[3][2])
                try: V = verts(R.e(a[0]), a[1]); p = Vector(V[V[:, 2].argmin()])
                except Exception: continue
                own = {x[0].name for x in whole}; q = p+Vector((0, 0, -.0005)); gap = None
                for _ in range(8):
                    h = R.cast(q, Vector((0, 0, -1)), 20, camera=False)
                    if not h: break
                    if h[4].name not in own: gap = p.z-h[1].z; under = h[4].name; break
                    q = h[1]+Vector((0, 0, -.0005))
                if gap is None or gap > .005: fl.append((min(x[0] for x in byf[f]), f'“{grp[0][0].name}”{"（整组 "+rn+"）" if rn!=grp[0][0].name else ""}谁也没挨着，'+(f'底下离“{under}”{dist(gap)}' if gap else '底下什么都没有')+f'（第{f}帧）'))
    return [x[1] for x in sorted(fl)], [x[1] for x in sorted(pn, reverse=True)]

def cue_rows(A):
    T = sys.modules.get('text3d'); L = list(getattr(T, 'CUES', []) or []); rows = []; FPS = S.render.fps
    if not L: return ['没有字幕数据（text3d.CUES 是空的）'], ''
    def text(c): return ' '.join(str(c.get(k) or '') for k in (('name', 'role') if c['k'] == 'card' else ('zh',))).replace('\n', '')
    size = lambda s: len(re.findall(r'[\u3400-\u9fff]', s))+len(re.findall(r'[A-Za-z][A-Za-z\'.]*|\d[\d,.]*', s))
    L.sort(key=lambda c: c['f0']); low = [c for c in L if c['k'] in ('line', 'narr')]
    for c in L:
        s = text(c); need = size(s)/6+.6; has = (c['f1']-c['f0'])/FPS
        if has < need-.05: rows.append(f'来不及读：“{s}”第{c["f0"]:.0f}–{c["f1"]:.0f}帧只有{has:.1f}秒，要{need:.1f}秒')
        if c['f1'] > S.frame_end+1 or c['f0'] < S.frame_start: rows.append(f'出了镜头范围：“{s}”第{c["f0"]:.0f}–{c["f1"]:.0f}帧（镜长{S.frame_end}帧）')
        if c['k'] != 'card' and size(s) > 24: rows.append(f'单句太长：“{s}”{size(s)}字，最好拆成两句')
    for a, b in zip(low, low[1:]):
        if b['f0'] < a['f1']-.5: rows.append(f'叠在一起：“{text(a)}”和“{text(b)}”重了{(a["f1"]-b["f0"])/FPS:.1f}秒')
        elif b['f0']-a['f1'] < 2: rows.append(f'两句之间没有空隙：第{b["f0"]:.0f}帧“{text(b)}”紧跟上一句')
    on = lambda f: any(c['f0'] <= f <= c['f1'] for c in low); bad = defaultdict(list)
    for f, n, r, w, sh in A.low:
        if on(f) and r > .3 and w > .3 and sh < .6: bad[n].append((w, f))
    for n, l in bad.items(): rows.append(f'字幕压着主体：第{runs([x[1] for x in l],STEP)}帧“{n}”占了画面下方两成的{max(l)[0]*100:.0f}%')
    talk = sum(c['f1']-c['f0'] for c in low)/max(1, S.frame_end-S.frame_start+1); return rows, f'{len(L)}条，占镜长{talk*100:.0f}%'

def guard(name, fn, default):
    try: return fn()
    except Exception as e:
        SKIPPED.append(f'{name}出错没查完：{type(e).__name__} {e}'); traceback.print_exc(); return default
def main():
    take = next((os.path.basename(os.path.dirname(os.path.abspath(a))) for a in sys.argv if a.endswith('take.py')), S.name); f0 = S.frame_current
    if not S.camera: say('场景没有相机'); return
    sync(); mods(False); C, P, ctr, mv = pass1(); t1 = time.time()-T0; mods(True); bpy.context.view_layer.update()
    A = Acc(); A.fs = []; guard('构图', lambda: pass2(C, P, A), None); t2 = time.time()-T0
    fl, pn = guard('悬空互穿', lambda: touch(A, C), ([], []))
    cr, cs = guard('镜头运动', lambda: camera_rows(C), ([], {})); nr = guard('机位远近', lambda: near_rows(A, C), []); fr_ = guard('对焦', lambda: focus_rows(A), [])
    co, top = guard('构图汇总', lambda: comp_rows(A), ([], '')); m1, m2, m3 = guard('近处细节', lambda: mesh_rows(A), ([], [], [])); lr, lt = guard('光', lambda: light_rows(A), ([], '')); mr = guard('物体瞬移', lambda: move_rows(P, ctr), []); qr, qt = guard('字幕', lambda: cue_rows(A), ([], ''))
    say(f'===== {take}　{S.frame_start}–{S.frame_end}帧　{S.render.fps}帧/秒 =====')
    if cs:
        say(f'总表｜机位 走{cs["path"]:.1f}米，均{cs["sp"][0]:.2f}、最快{cs["sp"][1]:.2f}米/秒（第{cs["sp"][2]}帧）；加速度最大{cs["ac"][0]:.1f}米/秒²（第{cs["ac"][1]}帧）；高{cs["z"][0]:.2f}到{cs["z"][1]:.2f}米')
        say(f'　　｜转向 均{cs["an"][0]:.0f}、最快{cs["an"][1]:.0f}度/秒（第{cs["an"][2]}帧）；焦距{cs["le"][0]:.0f}到{cs["le"][1]:.0f}毫米')
    if A.fs:
        pick = [A.focus[i] for i in sorted({0, len(A.focus)//2, len(A.focus)-1})]; say('　　｜清楚的范围 '+'；'.join(f'第{x[0]}帧 {dist(x[5])}到{dist(x[6]) if x[6]<1e4 else "无穷远"}（对焦{dist(x[1])}，f/{x[8]:.1f}）' for x in pick))
    say(f'　　｜画面 {top}'); say(f'　　｜光 {lt}'); say(f'　　｜字幕 {qt}')
    for t, r in (('镜头运动', cr), ('机位和穿模', nr), ('对焦', fr_), ('构图', co), ('近处面数', m1), ('近处贴图', m2), ('近处材质', m3), ('光', lr), ('悬空', fl), ('互穿', pn), ('瞬移', mr), ('字幕', qr)): section(t, r)
    say(f'用时{time.time()-T0:.0f}秒（逐帧{t1:.0f}，构图{t2-t1:.0f}）'+('；没查完：'+'；'.join(SKIPPED) if SKIPPED else '')); S.frame_set(f0)
guard('整体', main, None); txt = '\n'.join(OUT) if OUT else '检查没跑成：'+'；'.join(SKIPPED); print('\n#CHK#\n'+txt+'\n#END#', flush=True)
if os.environ.get('CHK_OUT'):
    os.makedirs(os.path.dirname(os.path.abspath(os.environ['CHK_OUT'])), exist_ok=True); open(os.environ['CHK_OUT'], 'w', encoding='utf-8').write(txt+'\n')
