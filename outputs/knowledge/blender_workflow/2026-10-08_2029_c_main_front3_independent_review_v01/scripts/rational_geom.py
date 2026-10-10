"""C's exact binary64-as-rational convex geometry, independent of B43 code."""
from fractions import Fraction


def rat(x):
    if isinstance(x, Fraction):
        return x
    if isinstance(x, str):
        return Fraction(x)
    return Fraction(*float(x).as_integer_ratio())


def pt(v):
    return tuple(map(rat, v))


def area(poly):
    if len(poly) < 3:
        return Fraction(0)
    return sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(poly, poly[1:] + poly[:1])) / 2


def orient(poly):
    return poly if area(poly) >= 0 else list(reversed(poly))


def det(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def dedup(poly):
    out = []
    for p in poly:
        if not out or p != out[-1]:
            out.append(p)
    if len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


def cut(poly, measure, keep_positive=True):
    """Clip a convex polygon by an affine nonnegative (or nonpositive) halfspace."""
    out = []
    sign = 1 if keep_positive else -1
    for p, q in zip(poly, poly[1:] + poly[:1]):
        a, b = sign * measure(p), sign * measure(q)
        if a >= 0:
            out.append(p)
        if (a >= 0) != (b >= 0):
            out.append(tuple(p[k] + (q[k] - p[k]) * a / (a - b) for k in range(2)))
    return dedup(out)


def intersection(subject, clipper):
    rem = orient(subject)
    clipper = orient(clipper)
    for p, q in zip(clipper, clipper[1:] + clipper[:1]):
        rem = cut(rem, lambda x, p=p, q=q: det(p, q, x))
        if not rem:
            break
    return orient(rem)


def subtract(subject, clipper):
    """Partition subject minus convex clipper into disjoint positive area pieces."""
    rem = orient(subject)
    clipper = orient(clipper)
    out = []
    for p, q in zip(clipper, clipper[1:] + clipper[:1]):
        measure = lambda x, p=p, q=q: det(p, q, x)
        outside = cut(rem, measure, False)
        if area(outside) != 0:
            out.append(orient(outside))
        rem = cut(rem, measure, True)
        if not rem:
            break
    return out


def bounds(poly):
    return (min(p[0] for p in poly), min(p[1] for p in poly), max(p[0] for p in poly), max(p[1] for p in poly))


def boxes_touch(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def plane(tri):
    a, b, c = tri
    nx = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])
    ny = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
    nz = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if nz == 0:
        return None
    u, v = -nx / nz, -ny / nz
    return u, v, a[2] - u * a[0] - v * a[1]


def height(f, xy):
    return f[0] * xy[0] + f[1] * xy[1] + f[2]


def segment_interval(a, b, polygon):
    """Closed t interval where a+t(b-a) lies in a convex CCW polygon."""
    lo, hi = Fraction(0), Fraction(1)
    for p, q in zip(polygon, polygon[1:] + polygon[:1]):
        c0, c1 = det(p, q, a), det(p, q, b)
        dc = c1 - c0
        if dc == 0:
            if c0 < 0:
                return None
        elif dc > 0:
            lo = max(lo, -c0 / dc)
        else:
            hi = min(hi, -c0 / dc)
        if lo > hi:
            return None
    return lo, hi


def union_covers_unit(intervals):
    right = Fraction(0)
    begun = False
    for left, end in sorted(intervals):
        if left > right or (not begun and left > 0):
            return False
        right = max(right, end)
        begun = True
    return begun and right >= 1
