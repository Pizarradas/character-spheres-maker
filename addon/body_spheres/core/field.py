# SPDX-License-Identifier: GPL-3.0-or-later
"""Campo de distancia de la figura."""
import numpy as np

from .links import Links
from .rotation import qmat
from .spheres import warp_segment

MAX_CELLS = 9_000_000


def _refine(C, ln, amount, n=5):
    """Divide cada tramo siguiendo una curva suave cuando la cadena continúa
    más o menos recta. Las articulaciones muy dobladas se quedan marcadas.
    Devuelve [(a, b, Ea, Eb, cadena)]."""
    segs = ln.segs
    L = [float(np.linalg.norm(C[i] - C[p])) for p, i in segs]
    U = [(C[i] - C[p]) / max(l, 1e-9) for (p, i), l in zip(segs, L)]
    dE = [(b - a) / max(l, 1e-9) for a, b, l in zip(ln.Ea, ln.Eb, L)]
    T0, T1 = list(U), list(U)
    G0, G1 = list(dE), list(dE)
    curved = set()
    for a, b, flip, c in ln.joins:
        w = amount * float(np.clip((c - 0.2) / 0.5, 0, 1))
        if w <= 0 or min(L[a], L[b]) < 1e-9:
            continue
        # tangente común en el nodo donde a llega y b sale
        ua, ga = (-U[a], -dE[a]) if flip else (U[a], dE[a])
        t = ua * L[b] + U[b] * L[a]
        t = t / max(np.linalg.norm(t), 1e-9)
        pr, den = ga * dE[b], ga + dE[b]
        g = np.where(pr > 0, 2 * pr / np.where(np.abs(den) < 1e-12, 1, den), 0)
        T0[b], G0[b] = U[b] + (t - U[b]) * w, dE[b] + (g - dE[b]) * w
        ta, gg = ua + (t - ua) * w, ga + (g - ga) * w
        if flip:
            T0[a], G0[a] = -ta, -gg
        else:
            T1[a], G1[a] = ta, gg
        curved.update((a, b))
    out = []
    for k, (p, i) in enumerate(segs):
        E0, E1 = ln.Ea[k], ln.Eb[k]
        if k not in curved:
            out.append((C[p], C[i], E0, E1, ln.chain[k], k))
            continue
        pts = []
        for u in np.linspace(0, 1, n + 1):
            h0, h1 = 2 * u ** 3 - 3 * u * u + 1, -2 * u ** 3 + 3 * u * u
            t0, t1 = (u ** 3 - 2 * u * u + u) * L[k], (u ** 3 - u * u) * L[k]
            c = C[p] * h0 + C[i] * h1 + T0[k] * t0 + T1[k] * t1
            e = E0 * h0 + E1 * h1 + G0[k] * t0 + G1[k] * t1
            lin = E0 * (1 - u) + E1 * u
            if np.linalg.eigvalsh(e)[0] < 0.7 * np.linalg.eigvalsh(lin)[0]:
                e = lin
            pts.append((c, e))
        out += [(x[0], y[0], x[1], y[1], ln.chain[k], k) for x, y in zip(pts, pts[1:])]
    return out


def _cone_t(y, x, L, r1, r2):
    s = (r1 - r2) / L
    return np.clip((y - x * (s / np.sqrt(1 - s * s))) / L, 0, 1)


def _shrink(E, rho):
    w, v = np.linalg.eigh(E)
    return (v * np.maximum(w - rho, 0.2 * rho)) @ v.T


def _ellipsoid_segment(P, a, b, E1, E2, quick=False):
    """Distancia aproximada a un tramo entre dos elipsoides, y su parámetro."""
    W, ba, L, r1, r2 = warp_segment(a, b, E1, E2)
    if L <= abs(r1 - r2) + 1e-6:
        t = np.full(P.shape[:-1], 0.0 if r1 >= r2 else 1.0, np.float32)
        fixed = True
    else:
        v = (P - a.astype(np.float32)) @ W.T.astype(np.float32)
        y = v @ (ba / L).astype(np.float32)
        x = np.sqrt(np.maximum((v * v).sum(-1) - y * y, 0))
        t = _cone_t(y, x, L, r1, r2).astype(np.float32)
        fixed = False
    e0 = np.array([E1[0, 0], E1[1, 1], E1[2, 2], E1[0, 1], E1[0, 2], E1[1, 2]], np.float32)
    e1 = np.array([E2[0, 0], E2[1, 1], E2[2, 2], E2[0, 1], E2[0, 2], E2[1, 2]], np.float32)
    vx, vy, vz = (P[..., k] - np.float32(a[k]) for k in range(3))
    bx, by, bz = (np.float32(b[k] - a[k]) for k in range(3))

    def field(t, dist=False):
        A, B, C, D, E, F = (e0[k] + (e1[k] - e0[k]) * t for k in range(6))
        i0, i1, i2 = B * C - F * F, A * C - E * E, A * B - D * D
        i3, i4, i5 = E * F - D * C, D * F - E * B, D * E - A * F
        inv = 1 / np.maximum(A * i0 + D * i3 + E * i4, 1e-30)

        def solve(x, y, z):
            return ((i0 * x + i3 * y + i4 * z) * inv, (i3 * x + i1 * y + i5 * z) * inv,
                    (i4 * x + i5 * y + i2 * z) * inv)
        w = solve(vx - bx * t, vy - by * t, vz - bz * t)
        k = np.sqrt(w[0] ** 2 + w[1] ** 2 + w[2] ** 2)
        if not dist:
            return k
        # Distancia con signo a un convexo = máx. sobre normales n de
        # n·v - |E n|. Se parte del gradiente y se refina la normal; al ser
        # siempre cota inferior, no falla en formas muy planas.
        x, y, z = vx - bx * t, vy - by * t, vz - bz * t
        n = solve(*w)
        best = None
        last = 1 if quick else 2
        for step in range(last + 1):
            s = 1 / np.maximum(np.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2), 1e-20)
            n = (n[0] * s, n[1] * s, n[2] * s)
            g = (A * n[0] + D * n[1] + E * n[2], D * n[0] + B * n[1] + F * n[2],
                 E * n[0] + F * n[1] + C * n[2])
            sup = np.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2)
            d = x * n[0] + y * n[1] + z * n[2] - sup
            best = d if best is None else np.maximum(best, d)
            if step < last:
                s = 1 / np.maximum(sup, 1e-20)
                m = (x - (A * g[0] + D * g[1] + E * g[2]) * s,
                     y - (D * g[0] + B * g[1] + F * g[2]) * s,
                     z - (E * g[0] + F * g[1] + C * g[2]) * s)
                f = np.where(m[0] * n[0] + m[1] * n[1] + m[2] * n[2] < 0, -1, 1)
                n = tuple(u * f for u in m)
        return best

    if not fixed:           # busca el punto del tramo más cercano
        bk = field(t)
        for h in ((0.15,) if quick else (0.15, 0.04)):
            tm = np.clip(t, h, 1 - h)
            f0, f1, f2 = field(tm - h), field(tm), field(tm + h)
            den = f0 - 2 * f1 + f2
            step = np.where(den > 1e-5, h * 0.5 * (f0 - f2) / np.maximum(den, 1e-5), 0)
            cands = [np.clip(tm + step, 0, 1)]
            if h > 0.1 and not quick:
                cands += [np.zeros_like(t), np.ones_like(t)]
            for c in cands:
                c = c.astype(np.float32)
                k = field(c)
                better = k < bk
                t, bk = np.where(better, c, t), np.where(better, k, bk)
    d = field(t, True)
    if quick or fixed:
        return d, t
    flat = min(np.linalg.eigvalsh(e)[0] / np.linalg.eigvalsh(e)[2] for e in (E1, E2))
    if flat < 0.4:
        # En piezas planas el mínimo de k no coincide con el de la distancia
        for o in (-0.35, -0.12, 0.12, 0.35):
            d = np.minimum(d, field(np.clip(t + np.float32(o), 0, 1), True))
    return d, t


def segment_distance(P, a, b, Ea, Eb, rho, quick=False):
    r1, r2 = (float(np.cbrt(np.linalg.det(e))) for e in (Ea, Eb))
    if all(np.abs(e - np.eye(3) * r).max() < 1e-3 * r for e, r in ((Ea, r1), (Eb, r2))):
        v = P - a.astype(np.float32)
        ba = (b - a).astype(np.float32)
        L = float(np.linalg.norm(b - a))
        vv = np.einsum('ij,ij->i', v, v)
        if L <= abs(r1 - r2) + 1e-6:
            if r1 >= r2:
                return np.sqrt(vv) - np.float32(r1)
            return np.linalg.norm(P - b.astype(np.float32), axis=1) - np.float32(r2)
        y = v @ (ba / np.float32(L))
        x2 = np.maximum(vv - y * y, 0)
        t = _cone_t(y, np.sqrt(x2), np.float32(L), r1, r2).astype(np.float32)
        return np.sqrt(x2 + (y - t * np.float32(L)) ** 2) - (
            np.float32(r1) + np.float32(r2 - r1) * t)
    return _ellipsoid_segment(P, a, b, _shrink(Ea, rho), _shrink(Eb, rho),
                              quick)[0] - rho


def distance_field(sub, ln, K, KC, rho, origin, step, active, quick=False, count=0):
    """Distancia a la figura en las celdas activas de una rejilla.
    `active`: volumen con el índice de cada celda activa, o -1."""
    parent = ln.parent
    dims = np.array(active.shape)
    where = np.argwhere(active >= 0)
    n = len(where)
    P = (where * step + origin).astype(np.float32)
    del where
    nc = len(parent)
    kids = np.bincount([p for p in parent if p >= 0], minlength=nc)
    reach = [max([K[c]] + [K[k] for k in range(nc) if parent[k] == c]) for c in range(nc)]
    by = [[] for _ in range(nc)]
    for x in sub:
        by[x[4]].append(x)

    def box(lo, hi):
        i0 = np.clip(np.floor((lo - origin) / step).astype(int), 0, dims)
        i1 = np.clip(np.ceil((hi - origin) / step).astype(int) + 1, 0, dims)
        ids = active[tuple(slice(x, max(x, y)) for x, y in zip(i0, i1))]
        return ids[ids >= 0]
    left = {}       # cadenas hermanas que faltan por fundir en cada nodo
    for m in ln.node:
        left[m] = left.get(m, 0) + 1
    sisters = {}
    total = np.full(n, 1e3, np.float32)
    each = np.full((count, n), 1e3, np.float32) if count else None
    keep = {}
    for c in range(nc):         # un padre siempre va antes que sus hijos
        d = np.full(n, 1e3, np.float32)
        touched = []
        m = reach[c] + 2.5 * step
        for a, b, Ea, Eb, _, *seg in by[c]:
            lo = np.minimum(a - np.linalg.norm(Ea, axis=1), b - np.linalg.norm(Eb, axis=1)) - m
            hi = np.maximum(a + np.linalg.norm(Ea, axis=1), b + np.linalg.norm(Eb, axis=1)) + m
            ids = box(lo, hi)
            if not len(ids):
                continue
            ds = segment_distance(P[ids], a, b, Ea, Eb, rho, quick)
            d[ids] = np.minimum(d[ids], ds)
            if each is not None:
                q, ball = seg[1:]
                if q >= 0:
                    if ball:
                        ds = segment_distance(P[ids], b, b, Eb, Eb, rho, quick)
                    each[q, ids] = np.minimum(each[q, ids], ds)
            touched.append(ids)
        if not touched:
            keep[c] = d
            continue
        np.minimum(total, d, out=total)
        p = parent[c]
        if p >= 0 and K[c] > 0:
            ids = np.concatenate(touched)
            dc, dp = d[ids], keep[p][ids]
            w = np.maximum(K[c] - np.abs(dc - dp), 0)
            total[ids] = np.minimum(total[ids], np.minimum(dc, dp) - w * w / (4 * K[c]))
            m = ln.node[c]
            if m >= 0 and left[m] > 1 or m in sisters:
                # patas que nacen del mismo sitio: redondea el pliegue
                acc = sisters.get(m)
                if acc is None:
                    sisters[m] = d.copy()
                else:
                    ks = 0.6 * K[c]
                    da = acc[ids]
                    w = np.maximum(ks - np.abs(dc - da), 0)
                    acc[ids] = np.minimum(dc, da) - w * w / (4 * ks)
                    total[ids] = np.minimum(total[ids], acc[ids])
                left[m] -= 1
                if not left[m]:
                    sisters.pop(m, None)
        if kids[c]:
            keep[c] = d
        if p >= 0:
            kids[p] -= 1
            if not kids[p]:
                keep.pop(p, None)
    for (c, Ec, *_), k in zip(ln.carve, KC):
        e = np.linalg.norm(Ec, axis=1) + k + 2.5 * step
        ids = box(c - e, c + e)
        if len(ids):
            dv, dt = -segment_distance(P[ids], c, c, Ec, Ec, rho), total[ids]
            w = np.maximum(k - np.abs(dv - dt), 0)
            total[ids] = np.maximum(dv, dt) + w * w / (4 * max(k, 1e-9))
    for c, Ec, _ in ln.loose:
        e = np.linalg.norm(Ec, axis=1) + 2.5 * step
        ids = box(c - e, c + e)
        if len(ids):
            total[ids] = np.minimum(total[ids], segment_distance(P[ids], c, c, Ec, Ec, rho))
    if each is not None:
        return total, each, P
    return total


def prepare(tree, resolution, curve, quick, limbs=False):
    lo, hi = tree.bounds()
    h = float((hi - lo).max()) / resolution
    vol = float(np.prod((hi - lo) / h + 8))
    if vol > MAX_CELLS:
        h *= (vol / MAX_CELLS) ** (1 / 3)
    # Nada más fino que la malla: los filos se redondean con radio `rho`
    rho = np.float32(0.9 * h)
    rot = qmat(tree.Q)
    ax = np.maximum(tree.S * tree.R[:, None], 1.1 * h)
    E = (rot * ax[:, None, :]) @ np.swapaxes(rot, 1, 2)
    ln = Links.build(tree, E, limbs)
    return h, rho, E, ln, _refine(tree.C, ln, curve, 2 if quick else 5)
