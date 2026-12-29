# SPDX-License-Identifier: MIT
"""Del campo de distancia a una malla de quads."""
import numpy as np

from .field import distance_field, prepare


def skin_mesh(tree, resolution=160, blend=0.6, smooth=4, curve=1.0, quick=False):
    """Piel continua: cadenas fundidas + surface nets (todo quads).
    `quick`: aproximada, para refrescar mientras se arrastra."""
    h, rho, _, ln, sub = prepare(tree, resolution, curve, quick)
    K = [np.float32(1.3 * blend * r) for r in ln.start]
    KC = [np.float32(1.3 * blend * r) for _, _, r, _ in ln.carve]
    sym = tree.is_symmetric()
    V, F = solve_surface(sub, ln, K, KC, h, rho, sym, smooth, quick)
    return V, F


def bulge(ln, K, c):
    return K[c] / 4 if ln.parent[c] >= 0 else 0.0


def solve_surface(sub, ln, K, KC, h, rho, sym, smooth, quick):
    # al fundirse, dos esferas casi iguales abultan hasta un cuarto del radio de fusión
    ends = np.array([np.linalg.norm(e, axis=1) + bulge(ln, K, x[4]) for x in sub for e in x[2:4]]
                    + [np.linalg.norm(x[1], axis=1) for x in ln.loose])
    pts = np.array([c for x in sub for c in x[:2]] + [x[0] for x in ln.loose])
    lo, hi = (pts - ends).min(0), (pts + ends).max(0)
    origin = lo - 3 * h
    if sym:
        origin[0] = h / 2          # x=0 cae en el centro de una celda
    half = np.ceil((hi - origin) / h / 2).astype(int) + 2
    if quick:
        dims = tuple(half * 2)
        D = distance_field(sub, ln, K, KC, rho, origin, h, np.arange(
            int(np.prod(dims)), dtype=np.int32).reshape(dims), True).reshape(dims)
        return extract_surface(D, h, origin, sym, smooth)
    # Pasada gruesa: localiza la superficie. Pasada fina: solo cerca de ella.
    n = int(np.prod(half))
    coarse = distance_field(sub, ln, K, KC, rho, origin + h / 2, 2 * h,
                    np.arange(n, dtype=np.int32).reshape(half)).reshape(half)
    D = coarse.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    near = np.abs(D) < 3.4 * h
    active = np.full(D.shape, -1, np.int32)
    active[near] = np.arange(int(near.sum()), dtype=np.int32)
    D[near] = distance_field(sub, ln, K, KC, rho, origin, h, active)
    del active, near
    return extract_surface(D, h, origin, sym, smooth)


def extract_surface(D, h, origin, sym, smooth):
    if sym:
        origin[0] = -h * (D.shape[0] - 0.5)
        D = np.concatenate([D[::-1], D], 0)
    V, F = _surface_nets(D)
    V = V * h + origin
    if smooth:
        V = _taubin(V, F, smooth)
        if sym:
            V[np.abs(V[:, 0]) < h * 1e-3, 0] = 0.0
    return V, F


_CORN = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)])


_EDGES = [(a, b) for a in range(8) for b in range(a + 1, 8)
          if np.abs(_CORN[a] - _CORN[b]).sum() == 1]


def _close_diagonals(D):
    """Rellena caras en damero (dos esquinas opuestas dentro y dos fuera),
    que son las que producirían aristas compartidas por cuatro caras."""
    for _ in range(6):
        found = False
        for a, b in ((0, 1), (0, 2), (1, 2)):
            X = np.moveaxis(D, (a, b), (0, 1))
            S = X < 0
            p, q, r, s = S[:-1, :-1], S[1:, 1:], S[1:, :-1], S[:-1, 1:]
            for m, o1, o2 in (((p & q & ~r & ~s), (1, 0), (0, 1)),
                              ((r & s & ~p & ~q), (0, 0), (1, 1))):
                e = np.argwhere(m)
                if not len(e):
                    continue
                found = True
                i1 = tuple((e + (*o1, 0)).T)
                i2 = tuple((e + (*o2, 0)).T)
                v1, v2 = X[i1], X[i2]
                fill = -1e-3 * np.abs(v1 + v2) - 1e-7
                X[tuple(k[v1 <= v2] for k in i1)] = fill[v1 <= v2]
                X[tuple(k[v2 <= v1] for k in i2)] = fill[v2 <= v1]
        if not found:
            break


def _surface_nets(D):
    _close_diagonals(D)
    S = D < 0
    cnt = np.zeros(tuple(n - 1 for n in D.shape), np.int8)
    for x, y, z in _CORN:
        cnt += S[x:D.shape[0] - 1 + x, y:D.shape[1] - 1 + y, z:D.shape[2] - 1 + z]
    cells = np.argwhere((cnt > 0) & (cnt < 8))
    idx = np.full(cnt.shape, -1, np.int64)
    idx[tuple(cells.T)] = np.arange(len(cells))
    val = np.stack([D[tuple((cells + c).T)] for c in _CORN], 1).astype(float)
    acc, n = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a, b in _EDGES:
        va, vb = val[:, a], val[:, b]
        m = (va < 0) != (vb < 0)
        t = va[m] / (va[m] - vb[m])
        acc[m] += _CORN[a] + (_CORN[b] - _CORN[a]) * t[:, None]
        n[m] += 1
    V = cells + acc / n[:, None]
    F = []
    for ax in range(3):
        s0 = np.take(S, np.arange(S.shape[ax] - 1), ax)
        s1 = np.take(S, np.arange(1, S.shape[ax]), ax)
        e = np.argwhere(s0 != s1)
        inside = s0[tuple(e.T)]
        u, w = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]
        q = np.stack([idx[tuple((e - o).T)] for o in (u + w, w, 0 * u, u)], 1)
        q[~inside] = q[~inside][:, ::-1]
        F.append(q)
    return V, np.concatenate(F)


def _taubin(V, F, iters):
    a = np.concatenate([F[:, k] for k in range(4)])
    b = np.concatenate([F[:, (k + 1) % 4] for k in range(4)])
    n = len(V)
    a, b = np.concatenate([a, b]), np.concatenate([b, a])
    deg = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
    for _ in range(iters):
        for lam in (0.5, -0.52):
            avg = np.stack([np.bincount(a, V[b, k], n) for k in range(3)], 1) / deg
            V = V + lam * (avg - V)
    return V


def bad_edges(F):
    """Número de aristas que no comparten exactamente dos caras."""
    a = np.concatenate([F[:, k] for k in range(4)]).astype(np.int64)
    b = np.concatenate([F[:, (k + 1) % 4] for k in range(4)]).astype(np.int64)
    key = np.minimum(a, b) * (int(F.max()) + 1) + np.maximum(a, b)
    return int((np.unique(key, return_counts=True)[1] != 2).sum())


def clean_skin(tree, resolution, blend, smooth, curve=1.0):
    """Como skin_mesh, probando resoluciones vecinas hasta que cierre limpia."""
    best = None
    for k in (0, 3, -3, 6, -6, 9, 12, 15):
        V, F = skin_mesh(tree, resolution + k, blend, smooth, curve)
        n = bad_edges(F)
        if best is None or n < best[0]:
            best = (n, V, F)
        if n == 0:
            break
    return best[1], best[2], best[0]
