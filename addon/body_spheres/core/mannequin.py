# SPDX-License-Identifier: MIT
"""Piel cortada en piezas con juntas."""
import numpy as np

from .field import distance_field, prepare
from .links import Links
from .pieces import FRONT_ARC, SLOPE, split_pieces
from .rotation import FLIP
from .surface import bulge, extract_surface, solve_surface
from .tree import Tree


def _smax(a, b, k):
    w = np.maximum(k - np.abs(a - b), 0)
    return np.maximum(a, b) + w * w / (4 * k)


FINE = 2.1      # cuánto más detalle llevan manos y pies en el maniquí


def mannequin_mesh(tree, resolution=160, blend=0.6, smooth=4, curve=1.0, quick=False,
                   gap=1.0):
    """La silueta fundida, cortada en piezas por juntas finas con bisel. Manos y
    pies se calculan aparte con más detalle: si no, los dedos no caben en la malla."""
    if quick:
        return _mannequin(tree, resolution, blend, smooth, curve, quick, gap)[:3]
    lo, hi = tree.bounds()
    tall = float((hi - lo).max())
    # El cuerpo se calcula sin dedos, que es lo más lento, y luego se cambian
    # sus manos y pies por los de detalle fino
    ends = [i for i in range(len(tree)) if _whole_end(tree, i)]
    skip = {k for i in ends for k in tree.branch(i)} - set(ends)
    own = None
    if skip:
        keep = [k for k in range(len(tree)) if k not in skip]
        body = tree.copy()
        body._remove(skip)
        lo, hi = body.bounds()
        V, F, G, own, h = _mannequin(body, resolution * float((hi - lo).max()) / tall, blend,
                                     smooth, curve, quick, gap, tall)
        own = [frozenset(keep[k] for k in o) for o in own]
        if all(frozenset([i]) in own for i in ends):
            full = {i: frozenset(k for k in tree.branch(i) if tree.V[k] >= 0) for i in ends}
            own = [full[min(o)] if len(o) == 1 and min(o) in full else o for o in own]
        else:           # alguna no va suelta: hay que hacerlo todo junto
            own = None
    if own is None:
        V, F, G, own, h = _mannequin(tree, resolution, blend, smooth, curve, quick, gap)
    parts, done = [], {}
    for g in range(int(G.max()) + 1):
        f = F[G == g]
        nodes = own[g] if g < len(own) else frozenset()
        if nodes and all(tree.T[i] in ('hand', 'foot') for i in nodes):
            twin = frozenset(int(tree.M[i]) for i in nodes)
            if twin != nodes and twin in done:
                a, b = done[twin]
                parts.append((a * FLIP, b[:, ::-1]))
                continue
            new = _fine_piece(tree, nodes, h / FINE, tall, blend, smooth, curve, gap)
            if new is not None:
                if tree.is_symmetric():
                    done[nodes] = new
                parts.append(new)
                continue
        ids, inv = np.unique(f, return_inverse=True)
        parts.append((V[ids], inv.reshape(f.shape)))
    off = np.cumsum([0] + [len(v) for v, _ in parts])
    return (np.concatenate([v for v, _ in parts]),
            np.concatenate([f + o for (_, f), o in zip(parts, off)]),
            np.concatenate([np.full(len(f), g) for g, (_, f) in enumerate(parts)]))


def _whole_end(tree, i):
    """¿Empieza en i una mano o un pie que forma una sola pieza?"""
    p = int(tree.P[i])
    return (tree.T[i] in ('hand', 'foot') and p >= 0 and not tree.V[i]
            and tree.T[p] != tree.T[i] and tree.J[p][0] >= 0
            and len(tree.links_from(p)) == 1
            and all(tree.J[k][0] < 0 for k in tree.branch(i) if not tree.V[k]))


def _fine_piece(tree, nodes, h, tall, blend, smooth, curve, gap):
    """Una pieza sola, con las esferas anteriores para que la junta coincida."""
    top = [i for i in nodes if not tree.V[i] and int(tree.P[i]) not in nodes]
    if len(top) != 1 or tree.P[top[0]] < 0:
        return None
    before, p = [], int(tree.P[top[0]])
    while p >= 0 and len(before) < 2:
        before.append(p)
        p = int(tree.P[p])
    ids = before[::-1] + tree.branch(top[0])
    new = {k: n for n, k in enumerate(ids)}
    t = Tree(tree.C[ids], tree.R[ids], [new.get(int(tree.P[k]), -1) for k in ids],
             [-1] * len(ids), tree.S[ids], tree.Q[ids], [tree.T[k] for k in ids],
             tree.V[ids], [tree.N[k] for k in ids], tree.J[ids])
    lo, hi = t.bounds()
    V, F, G, own, _ = _mannequin(t, float((hi - lo).max()) / h, blend, smooth, curve,
                                 False, gap, tall, True)
    want = {new[k] for k in nodes}
    for g, o in enumerate(own):
        if o == want:
            f = F[G == g]
            keep, inv = np.unique(f, return_inverse=True)
            return V[keep], inv.reshape(f.shape)
    return None


def _mannequin(tree, resolution, blend, smooth, curve, quick, gap, tall=None, end=False):
    """Devuelve también las esferas de cada grupo y el tamaño de celda."""
    h, rho, E, ln, sub = prepare(tree, resolution, curve, quick or end, True)
    piece, n = split_pieces(tree, ln)
    K = [np.float32(1.3 * blend * r) for r in ln.start]
    KC = [np.float32(1.3 * blend * r) for _, _, r, _ in ln.carve]
    lo, hi = tree.bounds()
    tall = tall or float((hi - lo).max())
    slit = np.float32(max(.0011 * tall * gap, .10 * h))
    bevel = np.float32(max(.0075 * tall * gap, 1.2 * h))
    sym = tree.is_symmetric()
    # Entre tramos seguidos la junta es un plano (o un arco) en la esfera; entre
    # una extremidad y el cuerpo, la línea que queda a igual distancia de ambos.
    planes = {}
    for a, b, flip, _ in ln.joins:
        ga, gb = piece[a], piece[b]
        if ga == gb:
            continue
        m = ln.segs[b][0]
        ua = tree.C[ln.segs[a][1]] - tree.C[ln.segs[a][0]]
        ub = tree.C[ln.segs[b][1]] - tree.C[m]
        ua, ub = (u / max(np.linalg.norm(u), 1e-9) for u in (-ua if flip else ua, ub))
        t = ua + ub
        t = t / max(np.linalg.norm(t), 1e-9)
        size = float(np.linalg.norm(E[m], axis=1).max())
        arc, deep = float(tree.J[m][1]) / size, 0.0
        if tree.J[m][0] == FRONT_ARC:
            deep = float(np.linalg.norm(E[m][1]))
        planes[ga, gb] = (tree.C[m], t, arc, 1, deep)
        planes[gb, ga] = (tree.C[m], t, arc, -1, deep)
    # Ingle: un plano que sube desde la entrepierna con la inclinación pedida
    for k, (p, i) in enumerate(ln.segs):
        if tree.J[i][0] != SLOPE or p == i or tree.V[i]:
            continue
        ga = next((piece[j] for j, x in enumerate(ln.segs) if p in x and j != k
                   and tree.J[x[1]][0] != SLOPE and not tree.V[x[1]]), piece[k])
        a, side = float(tree.J[i][1]), np.sign(tree.C[i][0]) or 1
        t = np.array([side * np.sin(a), 0, -np.cos(a)])
        # si la pierna se levanta, la junta gira con ella a medias
        leg = next((j for j in tree.links_from(i) if tree.J[j][0] != SLOPE), None)
        if leg is not None:
            u = tree.C[leg] - tree.C[i]
            t = t + .7 * (u / max(np.linalg.norm(u), 1e-9) + (0, 0, 1))
            t = t / max(np.linalg.norm(t), 1e-9)
        if ga != piece[k]:
            planes[ga, piece[k]] = (tree.C[i], t, 0.0, 1, 0.0)
            planes[piece[k], ga] = (tree.C[i], t, 0.0, -1, 0.0)
    # Dueño de cada tramo. Al medir de quién es cada punto, una extremidad
    # empieza en su primera esfera y no dentro del cuerpo.
    first = {}
    for k, (p, i) in enumerate(ln.segs):
        first.setdefault(ln.chain[k], k)
    starts = {k for c, k in first.items() if ln.parent[c] >= 0
              and ln.segs[k][0] != ln.segs[k][1] and tree.J[ln.segs[k][1]][0] != -2}
    last = {x[5]: j for j, x in enumerate(sub)}
    tagged = []
    for j, x in enumerate(sub):
        k = x[5]
        if k in starts:
            tagged.append((*x[:4], x[4], k, piece[k] if last[k] == j else -1, True))
        else:
            tagged.append((*x[:4], x[4], k, piece[k], False))

    ends = np.array([np.linalg.norm(e, axis=1) + bulge(ln, K, x[4]) for x in sub for e in x[2:4]])
    pts = np.array([c for x in sub for c in x[:2]])
    lo, hi = (pts - ends).min(0), (pts + ends).max(0)
    origin = lo - 3 * h
    if sym:
        origin[0] = h / 2
    half = np.ceil((hi - origin) / h / 2).astype(int) + 2
    body = Links()
    body.parent, body.start, body.node, body.carve = ln.parent, ln.start, ln.node, ln.carve
    mate = list(range(n))
    if sym:
        for k, (p, i) in enumerate(ln.segs):
            j = int(tree.M[i])
            for k2, (p2, i2) in enumerate(ln.segs):
                if i2 == j and (p2 == i2) == (p == i):
                    mate[piece[k]] = piece[k2]

    def cut(D, each, P):
        """Campo de cada pieza: la silueta menos lo que toca a las demás."""
        near = each < 1e2
        out = np.empty_like(each)
        for q in range(n):
            f = D
            for o in range(n):
                if o == q:
                    continue
                both = near[q] & near[o]
                if not both.any():
                    continue
                if (q, o) in planes:
                    c, t, arch, sg, deep = planes[q, o]
                    v = P[both] - c.astype(np.float32)
                    sep = v @ t.astype(np.float32)
                    if arch:
                        bow = np.float32(arch) * v[:, 0] ** 2
                        if deep:    # por detrás se curva un poco al revés
                            bow = bow * np.clip(.4 - v[:, 1] / np.float32(deep), -.3, 1)
                        # sin esto la ranura se estrecha y se dentea donde sube el arco
                        steep = 1 + (2 * np.float32(arch) * v[:, 0]) ** 2
                        sep = (sep + bow) / np.sqrt(steep)
                    sep = sep * np.float32(sg)
                else:
                    sep = (each[q][both] - each[o][both]) * .5
                if f is D:
                    f = D.copy()
                f[both] = _smax(f[both], sep + slit, bevel)
            out[q] = np.where(near[q], f, 1e2)
        return out
    cells = int(np.prod(half))
    coarse = cut(*distance_field(tagged, body, K, KC, rho, origin + h / 2, 2 * h,
                         np.arange(cells, dtype=np.int32).reshape(half), quick, n))
    band = (np.abs(coarse) < 3.8 * h).any(0).reshape(half)
    band = band.repeat(2, 0).repeat(2, 1).repeat(2, 2)
    active = np.full(band.shape, -1, np.int32)
    active[band] = np.arange(int(band.sum()), dtype=np.int32)
    fine = cut(*distance_field(tagged, body, K, KC, rho, origin, h, active, quick, n))
    Vs, Fs, Gs, off, g = [], [], [], 0, 0

    def put(V, F):
        nonlocal off, g
        Vs.append(V)
        Fs.append(F + off)
        Gs.append(np.full(len(F), g))
        off += len(V)
        g += 1

    own = []

    def nodes(q):
        return frozenset(ln.segs[k][1] for k in range(len(piece)) if piece[k] == q)

    def volume(q):
        D = coarse[q].reshape(half).repeat(2, 0).repeat(2, 1).repeat(2, 2)
        D[band] = fine[q]
        return D
    for q in range(n):
        m = mate[q]
        if m < q and m != q and sym:
            continue
        a, D = q, volume(q)
        if sym and m != q:      # se queda con la del lado +X
            tip = next(ln.segs[k][1] for k in range(len(piece)) if piece[k] == q)
            if tree.C[tip][0] < 0:
                a, D = m, volume(m)
        where = np.argwhere(D < 2 * h)
        if not len(where):
            continue
        l0 = np.maximum(where.min(0) - 2, 0)
        l1 = where.max(0) + 3
        central = sym and m == q
        twin, over = None, 2
        if sym and not central:
            # lo que la pieza asoma al otro lado de x=0 es el reflejo de lo que
            # asoma su gemela a este
            twin = volume(mate[a])
            past = np.argwhere(twin < 2 * h)
            if len(past):
                l0 = np.minimum(l0, np.maximum(past.min(0) - 2, 0))
                l1 = np.maximum(l1, past.max(0) + 3)
                l0[0], over = 0, int(past[:, 0].max()) + 3
        start = origin + l0 * h
        box = D[tuple(slice(x, y) for x, y in zip(l0, l1))].copy()
        if twin is not None and l0[0] == 0:
            side = twin[:over, l0[1]:l1[1], l0[2]:l1[2]][::-1]
            box = np.concatenate([side, box], 0)
            start[0] -= len(side) * h
        if central and l0[0] > 0:
            continue
        V, F = extract_surface(box, h, start, central, smooth)
        if len(F):
            put(V, F)
            own.append(nodes(a))
            if sym and not central:
                put(V * FLIP, F[:, ::-1])
                own.append(nodes(mate[a]))
    for c, Ec, v in ln.loose:
        part = Links()
        part.loose = [(c, Ec, v)]
        part.parent, part.start, part.node = [], [], []
        if sym and not tree.is_central(v) and tree.C[v][0] < 0:
            continue
        V, F = solve_surface([], part, [], [], h, rho, sym and tree.is_central(v), smooth, quick)
        put(V, F)
        if sym and not tree.is_central(v):
            put(V * FLIP, F[:, ::-1])
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Gs), own, h
