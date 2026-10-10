"""Pure actual-triangle pair predicates reused from frozen B32, no Blender or file reads."""
import json, hashlib, time, itertools
from pathlib import Path
import numpy as np

def signed_area(p):
    return sum((p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) / 2 if len(p) > 2 else 0

def ccw(p):
    return p if signed_area(p) >= 0 else list(reversed(p))

def clip(p, bound):
    for (a, b) in zip(bound, bound[1:] + bound[:1]):
        old = p
        p = []
        if not old:
            break
        for (s, e) in zip(old, old[1:] + old[:1]):
            ds = cross(a, b, s)
            de = cross(a, b, e)
            si = ds >= -1e-12
            ei = de >= -1e-12
            if si != ei:
                t = ds / (ds - de)
                p.append([s[k] + t * (e[k] - s[k]) for k in range(2)])
            if ei:
                p.append(e)
    return p

def prepare(g):
    v = np.array(g['vertices'], dtype=float)
    tri = np.array([t['v'] for t in g['triangles']], dtype=int)
    xyz = v[tri]
    n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
    length = np.linalg.norm(n, axis=1)
    return {'g': g, 'v': v, 'tri': tri, 'xyz': xyz, 'lo': xyz.min(axis=1), 'hi': xyz.max(axis=1), 'n': n / length[:, None]}

def segment_hit(x, y, t):
    di = y - x
    e1 = t[1] - t[0]
    e2 = t[2] - t[0]
    h = np.cross(di, e2)
    det = float(e1 @ h)
    if abs(det) < 1e-12:
        return None
    inv = 1 / det
    s = x - t[0]
    u = inv * float(s @ h)
    if u < -1e-09 or u > 1 + 1e-09:
        return None
    q = np.cross(s, e1)
    w = inv * float(di @ q)
    if w < -1e-09 or u + w > 1 + 1e-09:
        return None
    t0 = inv * float(e2 @ q)
    return x + t0 * di if -1e-09 <= t0 <= 1 + 1e-09 else None

def benign(q, shared):
    if any((np.linalg.norm(q - p) <= eps for p in shared)):
        return True
    for (a, b) in itertools.combinations(shared, 2):
        v = b - a
        den = float(v @ v)
        if den <= 0:
            continue
        t = float((q - a) @ v) / den
        if -1e-09 <= t <= 1 + 1e-09 and np.linalg.norm(q - (a + t * v)) <= eps:
            return True
    return False

def coplanar_touch(pa, pb, axes):
    out = []
    for i in range(3):
        (a, b) = (pa[i], pa[(i + 1) % 3])
        (aa, bb) = (a[axes], b[axes])
        u = bb - aa
        for j in range(3):
            (c, e) = (pb[j], pb[(j + 1) % 3])
            (cc, ee) = (c[axes], e[axes])
            v = ee - cc
            den = u[0] * v[1] - u[1] * v[0]
            w = cc - aa
            if abs(den) > 1e-12:
                t = (w[0] * v[1] - w[1] * v[0]) / den
                s = (w[0] * u[1] - w[1] * u[0]) / den
                if -1e-09 <= t <= 1 + 1e-09 and -1e-09 <= s <= 1 + 1e-09:
                    out.append(a + t * (b - a))
            elif abs(w[0] * u[1] - w[1] * u[0]) < 1e-10:
                dd = float(u @ u)
                if dd <= 1e-20:
                    continue
                t0 = float((cc - aa) @ u) / dd
                t1 = float((ee - aa) @ u) / dd
                lo = max(0, min(t0, t1))
                hi = min(1, max(t0, t1))
                if hi >= lo - 1e-09:
                    out.extend([a + lo * (b - a), a + hi * (b - a)])
    return out

def audit(A, B, selfpair=False):
    hits = []
    candidatepairs = []
    coplanar = 0
    allowed = 0
    allpairs = len(A['tri']) * (len(A['tri']) - 1) // 2 if selfpair else len(A['tri']) * len(B['tri'])
    for (ia, pa) in enumerate(A['xyz']):
        mask = np.all(B['hi'] >= A['lo'][ia] - eps, axis=1) & np.all(B['lo'] <= A['hi'][ia] + eps, axis=1)
        for ib in np.flatnonzero(mask):
            ib = int(ib)
            if selfpair and ib >= ia:
                continue
            candidatepairs.append([ia, ib])
            pb = B['xyz'][ib]
            sharedids = set(map(int, A['tri'][ia])) & set(map(int, B['tri'][ib])) if selfpair else set()
            shared = [A['v'][i] for i in sharedids]
            na = A['n'][ia]
            nb = B['n'][ib]
            sameplane = np.linalg.norm(np.cross(na, nb)) < 1e-08 and max(abs((pb - pa[0]) @ na)) <= eps
            if sameplane:
                coplanar += 1
                axes = [k for k in range(3) if k != int(np.argmax(abs(na)))]
                q = clip(ccw(pa[:, axes].tolist()), ccw(pb[:, axes].tolist()))
                ar = abs(signed_area(q))
                if ar > area_eps:
                    hits.append({'a': ia, 'b': ib, 'kind': 'coplanar_positive_area', 'area': ar})
                    continue
                points = coplanar_touch(pa, pb, axes)
            else:
                points = []
                for (edges, face) in [(pa, pb), (pb, pa)]:
                    for j in range(3):
                        q = segment_hit(edges[j], edges[(j + 1) % 3], face)
                        if q is not None:
                            points.append(q)
            for q in points:
                if benign(q, shared):
                    allowed += 1
                    continue
                if not any((h.get('a') == ia and h.get('b') == ib and ('point' in h) and (np.linalg.norm(q - np.array(h['point'])) <= eps) for h in hits[-12:])):
                    hits.append({'a': ia, 'b': ib, 'kind': 'nonshared_contact', 'point': q.tolist(), 'shared_ids': sorted(sharedids)})
    return {'all_possible_pairs': allpairs, 'aabb_candidate_count': len(candidatepairs), 'aabb_pairs': candidatepairs, 'coplanar_pairs': coplanar, 'allowed_shared_boundary_points': allowed, 'unexpected': hits}
eps=1e-7
area_eps=1e-8
cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
