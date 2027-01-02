# SPDX-License-Identifier: MIT
"""Masas separadas y grupos de caras."""
import numpy as np

from .field import prepare, segment_distance
from .links import Links
from .rotation import FLIP
from .surface import solve_surface

# juntas especiales: la de una extremidad con el cuerpo, con su inclinación, y la que
# solo se arquea por delante
SLOPE, FRONT_ARC = 2, 3


def split_pieces(tree, ln):
    """Pieza a la que pertenece cada tramo. Se corta donde cambia la parte del
    cuerpo y en los estrechamientos (codo, rodilla, muñeca, cintura)."""
    size = tree.R * np.cbrt(tree.S.prod(1))
    entering, piece, n = {}, [], 0
    following = {}
    for a, b, _, _ in ln.joins:
        following[a] = b
    for k, (p, i) in enumerate(ln.segs):
        if not tree.V[i]:
            entering.setdefault(i, k)
    for k, (p, i) in enumerate(ln.segs):
        if tree.V[i] == 1:
            piece.append(-1)
            continue
        prev = entering.get(p)
        same = (p != i and prev is not None and prev < k and ln.chain[prev] == ln.chain[k]
                and following.get(prev) == k)
        flip = next((a for a, b, f, _ in ln.joins if f and b == k), None)
        if flip is not None:        # la raíz une sus dos lados
            prev, same = flip, True
        if same:
            before = ln.segs[prev][1] if flip is not None else ln.segs[prev][0]
            narrow = size[p] < .97 * size[before] and size[p] < .97 * size[i]
            turn = tree.T[i] != tree.T[p] and tree.T[p] != ''
            same = not narrow and not turn
            if ln.segs[prev][0] == ln.segs[prev][1] and prev is not None and flip is None:
                same = True         # la junta de esa esfera es con su padre
            elif tree.J[p][0]:
                same = tree.J[p][0] < 0 or tree.J[p][0] == SLOPE
        if prev is None and p != i:     # nace de la raíz: el primer tramo que sale de ella
            prev = next((j for j in range(k) if ln.segs[j][0] == p), None)
        if not same and p != i and tree.J[i][0] == -2 and prev is not None and (
                ln.chain[prev] != ln.chain[k]):
            same = True             # rama que no quiere junta: dedos con la palma
        if same:
            piece.append(piece[prev])
        else:
            piece.append(n)
            n += 1
    for k, (p, i) in enumerate(ln.segs):    # los volúmenes van con su esfera
        if piece[k] == -1:
            h = int(tree.P[i])
            piece[k] = piece[entering[h]] if h in entering else next(
                (piece[j] for j, x in enumerate(ln.segs) if h in x and piece[j] >= 0), 0)
    return piece, n


def _subset(ln, sub, keep, joint):
    """Links reducido a unos tramos, con las cadenas renumeradas. En la junta
    con la pieza anterior encoge un poco, para que no coincidan superficies."""
    out = Links()
    out.parent, out.start, out.node, out.fold = [], [], [], []
    ids = {}
    for k in keep:
        c = ln.chain[k]
        if c not in ids:
            ids[c] = len(out.parent)
            out.parent.append(ids.get(ln.parent[c], -1))
            out.start.append(ln.start[c])
            out.fold.append(ln.fold[c])
            out.node.append(-1)
    subs, seen = [], set()
    for a, b, Ea, Eb, c, k in sub:
        if k in keep:
            if k in joint and k not in seen:
                Ea = Ea * .95
            seen.add(k)
            subs.append((a, b, Ea, Eb, ids[c]))
    return out, subs


def pieces_mesh(tree, resolution=160, blend=0.6, smooth=4, curve=1.0, quick=False):
    """Cada masa por separado, solapada con sus vecinas, como un maniquí.
    Devuelve vértices, caras y grupo de cada cara."""
    h, rho, E, ln, sub = prepare(tree, resolution, curve, quick)
    piece, n = split_pieces(tree, ln)
    sym = tree.is_symmetric()
    Vs, Fs, Gs, off, g = [], [], [], 0, 0

    def put(V, F):
        nonlocal off, g
        Vs.append(V)
        Fs.append(F + off)
        Gs.append(np.full(len(F), g))
        off += len(V)
        g += 1

    def both(V, F, side):
        put(V, F)
        if side:
            put(V * FLIP, F[:, ::-1])
    jobs = []
    for q in range(n):
        keep = [k for k in range(len(ln.segs)) if piece[k] == q]
        tips = [ln.segs[k][1] for k in keep]
        jobs.append((keep, tips, None))
    for x in ln.loose:
        jobs.append(([], [x[2]], x))
    for keep, tips, loose in jobs:
        side = False
        central = {int(tree.M[i]) for i in tips} == set(tips)
        if sym and not central:
            i = tips[0]
            j = tree.pair(i)
            if (tree.C[i][0], -i) < (tree.C[j][0], -j):
                continue            # sale por reflejo de su pareja
            side = True
        joint = {k for k in keep if any(
            j not in keep and ln.segs[k][0] in ln.segs[j] and ln.segs[k][0] != ln.segs[k][1]
            for j in range(k))}
        part, subs = _subset(ln, sub, keep, joint)
        if loose is not None:
            part.loose = [loose]
        # Un hueco excava la pieza de su esfera y la que la continúa, pero no las ramas
        # que nacen de ella: un hocico no se recorta con la cuenca del ojo
        own = set(tips) | {ln.segs[k][0] for k in keep if ln.node[ln.chain[k]] != ln.segs[k][0]}
        part.carve = [x for x in ln.carve if x[3] in own] if keep else []
        K = part.reach(blend)
        KC = [np.float32(.5 * blend * x[2]) for x in part.carve]
        V, F = solve_surface(subs, part, K, KC, h, rho, sym and central, smooth, quick)
        if len(F):
            both(V, F, side)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Gs)


def face_groups(tree, V, F, resolution=160, curve=1.0):
    """Grupo de cada cara de la piel fundida: la pieza que tiene más cerca."""
    h, rho, E, ln, sub = prepare(tree, resolution, curve, True)
    piece, n = split_pieces(tree, ln)
    P = V[F].mean(1).astype(np.float32)
    best, out = np.full(len(P), 1e9, np.float32), np.zeros(len(P), int)
    todo = [(*x[:4], piece[x[5]]) for x in sub]
    todo += [(c, c, e, e, n + k) for k, (c, e, _) in enumerate(ln.loose)]
    for a, b, Ea, Eb, g in todo:
        m = 6 * h
        lo = np.minimum(a - np.linalg.norm(Ea, axis=1), b - np.linalg.norm(Eb, axis=1)) - m
        hi = np.maximum(a + np.linalg.norm(Ea, axis=1), b + np.linalg.norm(Eb, axis=1)) + m
        ids = np.flatnonzero(((P >= lo) & (P <= hi)).all(1))
        if len(ids):
            d = segment_distance(P[ids], a, b, Ea, Eb, rho, True)
            near = d < best[ids]
            best[ids[near]], out[ids[near]] = d[near], g
    return np.unique(out, return_inverse=True)[1]
