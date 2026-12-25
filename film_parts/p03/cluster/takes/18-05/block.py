"""render script"""
import math
T0, DT, NS = .20, .62, 11
PATH = [(-2.22, -6.95), (-2.34, -5.2), (-2.44, -3.9), (-2.66, -3.05), (-2.80, -2.35), (-2.68, -1.5), (-2.45, -.5), (-2.2, .95)]
def _spline(P, n=60):
    P = [tuple(2 * a - b for a, b in zip(P[0], P[1]))] + P + [tuple(2 * a - b for a, b in zip(P[-1], P[-2]))]; o = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n): u = k / n; o.append(tuple(.5 * (2 * b[q] + (c[q] - a[q]) * u + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * u * u + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * u**3) for q in (0, 1)))
    return o + [P[-2]]
_C = _spline(PATH); _S = [0.]
for _a, _b in zip(_C, _C[1:]): _S.append(_S[-1] + math.dist(_a, _b))
LEN = _S[-1]; STRIDE = LEN / NS
def at(s):
    e = min(LEN, max(0., s)); i = max(j for j in range(len(_S) - 1) if _S[j] <= e); u = (e - _S[i]) / (_S[i + 1] - _S[i]); a, b = _C[max(0, i - 8)], _C[min(i + 8, len(_C) - 1)]; n = math.dist(a, b); d = ((b[0] - a[0]) / n, (b[1] - a[1]) / n); p = [_C[i][q] + (_C[i + 1][q] - _C[i][q]) * u + d[q] * (s - e) for q in (0, 1)]; return p, d
def feet():
    """render script"""
    F = []
    for i in range(NS + 2):
        p, d = at(STRIDE * min(i, NS)); side = 1 if i % 2 == 0 else -1; g = .085; h = math.atan2(d[1], d[0]); f = 0.
        if i >= NS: h = math.radians(75); d = (math.cos(h), math.sin(h)); g = .118; f = .055 if side > 0 else -.035
        F.append((T0 + DT * i, p[0] + d[1] * side * g + d[0] * f, p[1] - d[0] * side * g + d[1] * f, h - math.radians(9) * side, side))
    return F
def walker(t): return at(STRIDE * min(NS, max(-1.5, (t - T0) / DT)))[0]
CP, CL, CZ = [], [], []
for _k in range(0, 9):
    _t = _k * .55; _p, _d = at(STRIDE * ((_t - T0) / DT)); CP.append((_t, (_p[0] - .50, _p[1] + .57, .43))); CL.append((_t, (_p[0] + .06, _p[1] - .42, .0))); CZ.append((_t, 45))
CP += [(5.15, (-3.26, -.76, .43)), (5.9, (-3.22, -.42, .43)), (6.7, (-3.04, -.14, .44)), (7.6, (-2.84, -.06, .46)), (8.6, (-2.68, -.08, .50)), (9.6, (-2.57, -.10, .555)), (10.8, (-2.47, -.10, .615)), (12.4, (-2.38, -.07, .68)), (14, (-2.31, -.02, .725))]
CL += [(5.15, (-2.62, -1.40, .0)), (5.9, (-2.44, -.54, .0)), (6.6, (-2.32, .32, .0)), (7.4, (-2.24, .86, .0)), (8.4, (-2.20, 1.06, .0)), (10.8, (-2.18, 1.08, .0)), (12.4, (-2.17, 1.08, .0)), (14, (-2.155, 1.09, .0))]
CZ += [(5.15, 45), (5.9, 44), (6.7, 46), (7.6, 50), (9.6, 56), (12.4, 56), (14, 57)]
