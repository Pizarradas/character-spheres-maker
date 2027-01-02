# SPDX-License-Identifier: MIT
"""Extraer, colocar y sustituir piezas."""
import numpy as np

from ..core.rotation import FLIP, QFLIP, qconj, qframe, qmat, qmul
from ..core.tree import Tree
from .labels import FRONT


def limb_frame(t, p):
    return qframe(t.direction(p)) if t.P[p] >= 0 else np.array(FRONT, float)


def extract(t, i):
    """Rama de i como pieza, relativa a la esfera de la que cuelga."""
    p = int(t.P[i])
    if p < 0:
        raise ValueError("la raíz no es una pieza")
    t = t.copy()
    if t.C[i][0] < -1e-6 and not t.is_central(i):
        t.C, t.Q = t.C * FLIP, t.Q * QFLIP
    if t.V[i]:
        raise ValueError("un volumen no es una pieza")
    ids = t.branch(i)
    new = {k: n for n, k in enumerate(ids)}
    q, r = limb_frame(t, p), t.R[p]
    central = t.is_central(i)
    return dict(
        kind='part', tag=t.T[i],
        C=((t.C[ids] - t.C[p]) @ qmat(q) / r).tolist(), R=(t.R[ids] / r).tolist(),
        P=[new.get(int(t.P[k]), -1) for k in ids],
        M=[new.get(int(t.M[k]), -1) if central else -1 for k in ids],
        S=t.S[ids].tolist(), Q=qmul(qconj(q), t.Q[ids]).tolist(),
        T=[t.T[k] for k in ids], V=t.V[ids].tolist(), N=[t.N[k] for k in ids],
        J=t.J[ids].tolist(), F=t.F[ids].tolist())


def attach_point(t, i, tag):
    """Si la esfera elegida ya es de esa parte, sube hasta donde nace."""
    while tag and t.T[i] == tag and t.P[i] >= 0:
        i = int(t.P[i])
    return i


def _reach(offsets, radii):
    return float((np.linalg.norm(offsets, axis=1) + radii).max())


def attach(t, i, part, sym):
    """Coloca la pieza en la esfera i, sustituyendo la que hubiera igual."""
    tag = part.get('tag', '')
    p = attach_point(t, i, tag)
    pair = t.pair(p) if sym else -1
    # una mano, pie o cabeza nueva conserva el tamaño de la que había
    fit = None
    if tag in ('hand', 'foot', 'head'):
        was = [k for c in t.links_from(p) if t.T[c] == tag for k in t.branch(c)]
        if was:
            fit = _reach(t.C[was] - t.C[p], t.R[was]), np.array(t.bounds(was))
    if tag:
        old = {k for q in (p, pair) if q >= 0 for c in t.children(q)
               if t.T[c] == tag for k in t.branch(c)}
        if old:
            remap = t._remove(old)
            p, pair = remap[p], remap.get(pair, -1)
    # orejas, cuernos y cola van derechos aunque la cabeza mire al frente
    upright = part.get('upright', False)
    q, r = np.array(FRONT, float) if upright else limb_frame(t, p), t.R[p]
    C = np.array(part['C'], float) @ qmat(q).T * r + t.C[p]
    Q = qmul(q, np.array(part['Q'], float))
    R = np.array(part['R'], float) * r
    if t.C[p][0] < -1e-6 and not t.is_central(p):
        # las piezas se guardan como lado +X
        twin = Tree([t.C[t.P[p]] * FLIP, t.C[p] * FLIP], [1, 1], [-1, 0], [-1, -1])
        qm = q if upright else limb_frame(twin, 1)
        C = (np.array(part['C'], float) @ qmat(qm).T * r + t.C[p] * FLIP) * FLIP
        Q = qmul(qm, np.array(part['Q'], float)) * QFLIP
    if fit:
        if tag == 'foot':           # mismo largo, con el talón y la planta donde estaban
            def box():
                return np.array(Tree(C, R, [-1] * len(R), [-1] * len(R), part['S'], Q,
                                     V=part.get('V')).bounds())
            f = np.linalg.norm(np.ptp(fit[1], 0)[1:]) / np.linalg.norm(np.ptp(box(), 0)[1:])
            C, R = t.C[p] + (C - t.C[p]) * f, R * f
            new = box()
            C = C + ((fit[1].sum(0) - new.sum(0))[0] / 2, fit[1][1][1] - new[1][1],
                     fit[1][0][2] - new[0][2])
        else:
            f = fit[0] / _reach(C - t.C[p], R)
            C, R = t.C[p] + (C - t.C[p]) * f, R * f
    n, m = len(t), len(R)
    VV, NN = part.get('V') or [0] * m, part.get('N') or [''] * m
    JJ = part.get('J') or [(0, 0)] * m
    FF = part.get('F') or [1.0] * m
    M = np.array(part['M'], int)
    own = sym and t.is_central(p) and (M >= 0).all()
    for k in range(m):
        pk = part['P'][k]
        t._append(C[k], R[k], n + pk if pk >= 0 else p, n + M[k] if own else -1,
                  part['S'][k], Q[k], part['T'][k], VV[k], NN[k], JJ[k], FF[k])
    twin = pair if pair >= 0 else (
        p if sym and t.is_central(p) and not own and abs(C[0][0]) > .5 * R[0] else -1)
    if twin >= 0:
        for k in range(m):
            pk = part['P'][k]
            t._append_mirror(n + k, n + m + pk if pk >= 0 else twin)
    return n
