# SPDX-License-Identifier: MIT
"""Piel adaptativa: de las esferas a una malla de quads que sigue su estructura.

1. Jaula. Cada esfera de la que salen varias ramas es una caja; cada rama nace
   de una cara distinta y avanza con anillos de cuatro lados hasta su punta.
2. Densidad. Cada nivel divide cada cara en cuatro (Catmull-Clark) y vuelve a
   apoyar los vértices sobre las esferas.

Un vértice solo mira las esferas vecinas en el árbol, no las que tenga cerca en
el espacio: dos dedos o dos muslos juntos nunca se funden."""
import itertools

import numpy as np

from .rotation import FLIP, qarc, qmat

MAX_SPLIT = 5           # divisiones por lado de una caja
SOFT, FILLET = .05, .08 # pliegues entre ramas: anchura y relleno, en radios
WEB = .22, .55          # lo que añade la membrana al máximo
REACH = 1.7             # hasta dónde llega, en radios de la esfera ramificada


def adaptive_mesh(tree, density=3, spans=1.0, smooth=1, web=0.0):
    """Vértices, quads y esfera a la que pertenece cada vértice.
    `density`: 1 es la jaula; cada nivel multiplica las caras por cuatro.
    `spans`: cantidad de anillos entre esferas.
    `web`: membrana en axilas, ingles y dedos, de 0 a 1."""
    cage = _Cage(tree, spans)
    V, F, own = np.array(cage.V), np.array(cage.F), np.array(cage.own)
    rank = _rank(tree)
    near = _Envelope(tree, web)
    for _ in range(density - 1):
        V, F, own = _subdivide(V, F, own, rank)
        V = _settle(V, F, own, near, smooth)
    return V, F, own


def _unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-12)


class Socket:
    """Cuenca: un volumen que hunde, abierto hacia fuera desde el centro de su esfera."""

    def __init__(self, t, v, R):
        h, p = int(t.P[v]), int(t.P[t.P[v]])
        # si está sobre el tramo, manda la esfera más cercana
        near = [k for k in (h, p) if k >= 0]
        self.host = min(near, key=lambda k: np.linalg.norm(t.C[v] - t.C[k]) - R[k])
        away = t.C[v] - t.C[self.host]
        self.d = _unit(away) if np.linalg.norm(away) > 1e-9 else np.array([0, -1.0, 0])
        big = float(R[self.host])
        self.r = min(float(R[v]), .8 * big)
        self.rim = float(np.sqrt(big ** 2 - self.r ** 2))
        self.at = float(np.clip(np.linalg.norm(away), .35 * self.r, self.rim - .1 * self.r))
        self.center = t.C[self.host] + self.d * self.at

    def inside(self, P):
        """Cuánto falta para salir de la cuenca por su pared, y hacia dónde."""
        v = P - self.center
        v = v - np.maximum(v @ self.d, 0)[:, None] * self.d
        l = np.maximum(np.linalg.norm(v, axis=1), 1e-9)
        return self.r - l, -v / l[:, None]


def sockets(tree, R):
    """Cuencas de cada esfera: {esfera: {volumen: Socket}}."""
    out = {}
    for v in np.flatnonzero(tree.V == -1):
        s = Socket(tree, int(v), R)
        out.setdefault(s.host, {})[int(v)] = s
    return out


def _rank(tree):
    """Orden para repartir los vértices entre esferas, igual en los dos lados."""
    depth = np.zeros(len(tree), int)
    for i in tree.order():
        if tree.P[i] >= 0:
            depth[i] = depth[tree.P[i]] + 1
    twin = np.where(tree.M >= 0, np.minimum(tree.M, np.arange(len(tree))), np.arange(len(tree)))
    return depth * len(tree) + twin


# -- jaula ---------------------------------------------------------------
class _Box:
    """Caja dividida en celdas. Sus caras se numeran mirando desde fuera."""
    cache = {}

    def __new__(cls, n):
        if n not in cls.cache:
            self = super().__new__(cls)
            self._build(n)
            cls.cache[n] = self
        return cls.cache[n]

    def _build(self, n):
        ids, cells = {}, []

        def vertex(p):
            return ids.setdefault(tuple(p), len(ids))
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for side in (0, n[ax]):
                for i, j in itertools.product(range(n[u]), range(n[w])):
                    q = []
                    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0, 0, 0]
                        p[ax], p[u], p[w] = side, i + a, j + b
                        q.append(vertex(p))
                    cells.append(q if side else q[::-1])
        self.cells = np.array(cells)
        grid = np.array(list(ids))
        P = np.tan((2 * grid / np.array(n) - 1) * np.pi / 4)
        self.dirs = P / np.linalg.norm(P, axis=1)[:, None]
        c = self.dirs[self.cells].mean(1)
        self.centers = c / np.linalg.norm(c, axis=1)[:, None]
        self.flip = np.array([ids[(n[0] - a, b, c)] for a, b, c in ids])
        key = {tuple(sorted(q)): k for k, q in enumerate(cells)}
        self.cell_flip = np.array([key[tuple(sorted(self.flip[q]))] for q in cells])
        a = self.cells.ravel()
        b = np.roll(self.cells, -1, 1).ravel()
        self.edges = np.concatenate([a, b]), np.concatenate([b, a])


def _assign(cost):
    """Reparte ramas (filas) entre celdas (columnas) sin repetir."""
    n = len(cost)
    pick = [-1] * n
    for k in np.argsort(-np.sort(cost, 1)[:, 0]):
        free = cost[k].copy()
        free[[c for c in pick if c >= 0]] = np.inf
        pick[k] = int(np.argmin(free))
    for _ in range(8):
        better = False
        for a, b in itertools.combinations(range(n), 2):
            if cost[a, pick[b]] + cost[b, pick[a]] < cost[a, pick[a]] + cost[b, pick[b]] - 1e-9:
                pick[a], pick[b] = pick[b], pick[a]
                better = True
        for k in range(n):
            free = cost[k].copy()
            free[[c for j, c in enumerate(pick) if j != k]] = np.inf
            c = int(np.argmin(free))
            if free[c] < cost[k, pick[k]] - 1e-9:
                pick[k], better = c, True
        if not better:
            break
    return pick, float(cost[np.arange(n), pick].sum())


class _Cage:
    def __init__(self, tree, spans):
        self.t, self.spans = tree, max(spans, 1e-3)
        self.E = tree.shapes()
        self.R = np.cbrt(np.linalg.det(self.E))
        self.sym = tree.is_symmetric()
        self.holes = sockets(tree, self.R)
        self.V, self.F, self.own = [], [], []
        for root in np.flatnonzero(tree.P < 0):
            if not tree.V[root]:
                self._box(int(root), None, None)

    def _add(self, i, points):
        self.V.extend(points)
        self.own.extend([i] * len(points))
        return list(range(len(self.V) - len(points), len(self.V)))

    def _bridge(self, a, b):
        self.F.extend((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]) for k in range(4))

    def _is_box(self, i):
        """Cajas: donde se ramifica, en la raíz, donde la cadena se dobla mucho y
        donde hay cuencas."""
        t, kids = self.t, self.t.links_from(i)
        if i in self.holes:
            return True
        if t.P[i] < 0 or len(kids) != 1:
            return t.P[i] < 0 or len(kids) > 1
        return _unit(t.direction(i)) @ _unit(t.C[kids[0]] - t.C[i]) < .1

    def _clear(self, i, j, r):
        """Distancia desde i a la que la rama hacia j deja de cruzarse con las demás."""
        t = self.t
        d = _unit(t.C[j] - t.C[i])
        others = t.links_from(i) + ([int(t.P[i])] if t.P[i] >= 0 else [])
        out = .85 * self.R[i] if self._is_box(i) else 0.0
        for k in others:
            if k != j:
                gap = np.arccos(np.clip(d @ _unit(t.C[k] - t.C[i]), -1, 1))
                out = max(out, min(r, self.R[k]) / max(np.tan(gap / 2), .05))
        return out

    # -- ramas
    def _limb(self, p, i, ring, corners):
        """Avanza desde el anillo `ring` de la esfera p hasta la esfera i y sigue."""
        t = self.t
        while True:
            a, b = t.C[p], t.C[i]
            L = float(np.linalg.norm(b - a))
            u = (b - a) / max(L, 1e-9)
            # anillo cuadrado, orientado con los lados de la cara de la que sale
            e = corners[0] + corners[1] - corners[2] - corners[3]
            e = _unit(e - u * (e @ u))
            f = np.cross(u, e)
            E = np.array([e - f, e + f, f - e, -e - f]) / np.sqrt(2)
            kids = t.links_from(i)
            box = self._is_box(i)
            r0, r1 = self.R[p], self.R[i]
            t0 = min(self._clear(p, i, min(r0, r1)), .8 * L)
            t1 = max(L - self._clear(i, p, r1), t0) if kids else L
            step = .8 * (r0 + r1) / self.spans
            # con sitio libre, el primer y el último anillo marcan el final del cruce
            count = max(int(round((t1 - t0) / step)) - 1, 0)
            for k in range(1, count + 1):
                s = (t0 + (t1 - t0) * k / (count + 1)) / max(L, 1e-9)
                M = self.E[p] * (1 - s) + self.E[i] * s
                ring = self._ring(i, a + u * s * L, E, M, ring)
            if box:
                self._box(i, ring, u, E)
                return
            if not kids and L < r0 and count == 0:
                # bulto pegado a su padre: basta con una cara levantada
                self.F.append(tuple(self._ring(i, b + self.E[i] @ u * .55, E, self.E[i] * .8, ring)))
                return
            n = _unit(u + _unit(t.C[kids[0]] - b)) if kids else u
            turn = qmat(qarc(u, n)).T
            corners = E @ turn
            if not kids or L > self._clear(p, i, min(r0, r1)) + .3 * r1:
                ring = self._ring(i, b, corners, self.E[i], ring)       # si no, sigue dentro del cruce
            if not kids:
                tip = self._ring(i, b + self.E[i] @ u * .72, E, self.E[i] * .72, ring)
                self.F.append(tuple(tip))
                return
            p, i = i, kids[0]

    def _ring(self, i, c, dirs, M, ring):
        new = self._add(i, [c + M @ e for e in dirs])
        self._bridge(ring, new)
        return new

    def _hole(self, i, k, cell):
        """Hunde una cara de la caja: borde, pared y fondo de la cuenca."""
        s = self.holes[i][k]
        P = np.array([self.V[x] for x in cell]) - self.t.C[i]
        e = [_unit(p - s.d * (p @ s.d)) for p in P]
        wall = self._add(k, [s.center + s.r * x for x in e])
        self._bridge(cell, wall)
        base = self._add(k, [s.center + s.r * (.7 * x - .7 * s.d) for x in e])
        self._bridge(wall, base)
        self.F.append(tuple(base))

    # -- cajas
    def _box(self, i, ring, u, E=None):
        t = self.t
        kids = t.links_from(i)
        central = t.is_central(i)
        dirs = [_unit(t.C[k] - t.C[i]) for k in kids]
        size = [min(self.R[k], self.R[i]) / self.R[i] for k in kids]
        holes = self.holes.get(i, {})
        dirs += [s.d for s in holes.values()]
        size += [s.r / self.R[i] for s in holes.values()]
        grown = kids + list(holes)
        if ring is not None:
            dirs.append(-u)
            size.append(1.0)
        axes = self._axes(i, kids, u, E)
        half = self.sym and central
        side = [0 if not half or k < 0 or t.is_central(k) else int(np.sign(t.pair(k) - k)) or 1
                for k in grown + [-1] * (ring is not None)]
        box, frame, pick = self._layout(np.array(dirs).reshape(-1, 3), axes, half, side)
        P = self._place(box, frame, pick, dirs, size, half)
        ids = np.array(self._add(i, [t.C[i] + self.E[i] @ p for p in P]))
        used = set(pick)
        self.F.extend(tuple(ids[q]) for k, q in enumerate(box.cells) if k not in used)
        if ring is not None:
            cell = ids[box.cells[pick[-1]]][::-1]
            A, B = np.array([self.V[k] for k in ring]), np.array([self.V[k] for k in cell])
            s = min(range(4), key=lambda s: ((A - np.roll(B, -s, 0)) ** 2).sum())
            self._bridge(ring, [int(x) for x in np.roll(cell, -s)])
        for k, c, s in zip(grown, pick, side):
            if s < 0:
                continue                        # lo crea su pareja
            cell = [int(x) for x in ids[box.cells[c]]]
            v0, f0 = len(self.V), len(self.F)
            if k in holes:
                self._hole(i, k, cell)
            else:
                self._limb(i, k, cell, np.array([self.V[x] for x in cell]))
            if s > 0:
                self._mirror(v0, f0, dict(zip(ids.tolist(), ids[box.flip].tolist())))

    def _mirror(self, v0, f0, shared):
        """Repite al otro lado lo creado desde v0 y f0."""
        v1, M = len(self.V), self.t.M
        move = lambda x: shared[x] if x < v0 else x - v0 + v1
        self.V.extend([v * FLIP for v in self.V[v0:v1]])
        self.own.extend([int(M[k]) for k in self.own[v0:v1]])
        self.F.extend([tuple(move(x) for x in f[::-1]) for f in self.F[f0:]])

    def _axes(self, i, kids, u, E):
        """Orientaciones que se prueban para la caja, con su penalización."""
        t = self.t
        if t.is_central(i):
            x = sum((t.C[k] - t.C[t.pair(k)] for k in kids if t.pair(k) > k), np.zeros(3))
            x = np.array([1.0, 0, 0]) if self.sym or np.linalg.norm(x) < 1e-6 else _unit(x)
            x = x * (np.sign(x[0]) or 1)
            z = u
            if z is None:
                mid = [k for k in kids if t.is_central(k)]
                z = t.C[max(mid, key=lambda k: self.R[k])] - t.C[i] if mid else np.array([0.0, 0, 1])
            z = _unit(z)
            x = _unit(x - z * (x @ z)) if abs(x @ z) < .95 else _unit(np.cross([0, 1.0, 0], z))
            return [(np.array([x, np.cross(z, x), z]), 0.0)]
        z = u if u is not None else _unit(t.C[kids[0]] - t.C[i]) if kids else np.array([0.0, 0, 1])
        x = _unit(E[0] - E[1]) if E is not None else _unit(np.cross(z, np.eye(3)[np.argmin(np.abs(z))]))
        y = np.cross(z, x)
        return [(np.array([np.cos(a) * x + np.sin(a) * y, np.cos(a) * y - np.sin(a) * x, z]),
                 .05 * abs(a)) for a in np.radians((0, 15, -15, 30, -30, 45))]

    def _layout(self, dirs, axes, half, side):
        """Caja más sencilla en la que cada rama tiene una celda en su dirección."""
        best = None
        top = MAX_SPLIT if len(dirs) > 5 else 3
        for n in itertools.product(range(1, top + 1), repeat=3):
            size = 2 * (n[0] * n[1] + n[1] * n[2] + n[0] * n[2])
            price = .012 * size
            if size < len(dirs) or best and price >= best[0]:
                continue
            box = _Box(n)
            x = box.centers[:, 0]
            for frame, extra in axes:
                cost = 1 - dirs @ frame.T @ box.centers.T
                if half:
                    for k, s in enumerate(side):
                        cost[k, (np.abs(x) > 1e-9) if s == 0 else (x * s < 1e-9)] = 50
                    keep = [k for k, s in enumerate(side) if s >= 0]
                    # cada par ocupa dos celdas simétricas: basta repartir un lado
                    part, total = _assign(cost[keep])
                    pick = [0] * len(side)
                    for k, c in zip(keep, part):
                        pick[k] = c
                    for k, s in enumerate(side):
                        if s < 0:
                            twin = [j for j in keep if side[j] > 0 and
                                    np.allclose(dirs[j] * FLIP, dirs[k], atol=1e-4)]
                            pick[k] = int(box.cell_flip[pick[twin[0]]])
                else:
                    pick, total = _assign(cost) if len(dirs) else ([], 0.0)
                total += price + extra
                if best is None or total < best[0]:
                    best = total, box, frame, pick
        return best[1:]

    def _place(self, box, frame, pick, dirs, size, half):
        """Direcciones de los vértices de la caja: las celdas con rama se centran en
        ella y el resto se reparte entre medias."""
        P = box.dirs @ frame
        goal, weight = np.zeros_like(P), np.zeros(len(P))
        for k, (c, d) in enumerate(zip(pick, dirs)):
            gap = min([np.arccos(np.clip(d @ o, -1, 1)) for j, o in enumerate(dirs) if j != k],
                      default=np.pi)
            a = min(np.arcsin(min(size[k], .82)), max(.56 * gap, .12))
            q = box.cells[c]
            e = P[q] @ qmat(qarc(P[q].mean(0), d)).T
            e = e - np.outer(e @ d, d)
            e /= np.maximum(np.linalg.norm(e, axis=1), 1e-9)[:, None]
            goal[q] += np.cos(a) * d + np.sin(a) * e
            weight[q] += 1
        fixed = weight > 0
        home = P.copy()
        P[fixed] = goal[fixed]
        a, b = box.edges
        deg = np.bincount(a, minlength=len(P))[:, None]
        for _ in range(40):
            P /= np.maximum(np.linalg.norm(P, axis=1), 1e-9)[:, None]
            m = np.stack([np.bincount(a, P[b, k], len(P)) for k in range(3)], 1)
            P[~fixed] = 2 * home[~fixed] + (m / deg)[~fixed]
        P /= np.maximum(np.linalg.norm(P, axis=1), 1e-9)[:, None]
        if half:
            P = (P + P[box.flip] * FLIP) / 2
        return P


# -- densidad ------------------------------------------------------------
def _subdivide(V, F, own, rank):
    """Un paso de Catmull-Clark en una malla cerrada de quads."""
    n, m = len(V), len(F)
    a, b = F.ravel(), np.roll(F, -1, 1).ravel()
    key = np.minimum(a, b) * n + np.maximum(a, b)
    edge, back = np.unique(key, return_inverse=True)
    back = back.reshape(-1)
    e0, e1 = edge // n, edge % n
    face = V[F].mean(1)
    mid = (V[e0] + V[e1]) / 2
    fid = np.repeat(np.arange(m), 4)
    k = np.bincount(back)[:, None]
    acc = np.stack([np.bincount(back, face[fid, c], len(edge)) for c in range(3)], 1) / k
    epoint = (mid + acc) / 2
    val = np.bincount(a, minlength=n)[:, None].astype(float)
    Q = np.stack([np.bincount(a, face[fid, c], n) for c in range(3)], 1) / val
    ends = np.concatenate([e0, e1])
    R = np.stack([np.bincount(ends, np.tile(mid[:, c], 2), n) for c in range(3)], 1) / val
    vpoint = (Q + 2 * R + (val - 3) * V) / val
    E = n + m + back.reshape(-1, 4)
    C = n + np.arange(m)
    G = np.stack([np.stack([F[:, j], E[:, j], C, E[:, j - 1]], 1) for j in range(4)], 1).reshape(-1, 4)

    def deepest(ids):
        o = own[ids]
        return np.take_along_axis(o, np.argmax(rank[o], 1)[:, None], 1)[:, 0]
    own = np.concatenate([own, deepest(F), deepest(np.stack([e0, e1], 1))])
    return np.concatenate([vpoint, face, epoint]), G, own


class _Envelope:
    """Superficie de las esferas y sus tramos, vista desde cada esfera."""

    def __init__(self, tree, web=0.0):
        t = tree
        self.web = web
        self.E, self.C = t.shapes(), t.C
        self.R = np.cbrt(np.linalg.det(self.E))
        self.round = bool(np.ptp(t.S, axis=1).max() < 1e-6) if len(t) else True
        touch = {i: set() for i in range(len(t))}
        for p, i in t.segments():
            touch[p].add((p, i))
            touch[i].add((p, i))
        for v in np.flatnonzero(t.V > 0):
            if t.V[v] == 1:
                touch[int(t.P[v])].add((int(v), int(v)))
        self.fork = {}          # esfera ramificada cuya membrana le toca
        self.near = {}
        for i in range(len(t)):
            ring = [i] + t.links_from(i) + ([int(t.P[i])] if t.P[i] >= 0 else [])
            self.fork[i] = next((k for k in (i, int(t.P[i])) if k >= 0 and len(t.links_from(k)) > 1), -1)
            self.near[i] = sorted(set().union(*(touch[j] for j in ring))) or [(i, i)]
        self.wall = {}
        self.holes = {i: [] for i in range(len(t))}
        for i, group in sockets(t, self.R).items():
            for j in [i] + t.links_from(i) + ([int(t.P[i])] if t.P[i] >= 0 else []):
                self.holes[j] += group.values()
            for v in group:         # la pared mira las mismas esferas que su borde
                self.near[v], self.holes[v], self.wall[v] = self.near[i], self.holes[i], i

    def nearest(self, V, own):
        """Distancia y dirección de salida en cada vértice. En el pliegue entre dos
        ramas las direcciones se mezclan y la superficie sube un poco: ahí la malla
        pasa de una a otra sin arrugarse."""
        D, N = np.empty(len(V)), np.empty_like(V)
        for i in np.unique(own):
            ids = np.flatnonzero(own == i)
            found = [self._segment(V[ids], p, k) for p, k in self.near[int(i)]]
            d = np.array([x[0] for x in found])
            n = np.array([x[1] for x in found])
            low = d.min(0)
            size = self.R[i] if i not in self.wall else self.R[self.wall[i]]
            w = np.exp((low - d) / ((SOFT + WEB[0] * self._webbed(V[ids], int(i))) * size))
            m = (w[..., None] * n).sum(0) / w.sum(0)[:, None]
            l = np.linalg.norm(m, axis=1)
            D[ids] = low - (FILLET + WEB[1] * self._webbed(V[ids], int(i))) * size * (1 - l)
            flat = l < .05
            m[flat] = n[np.argmin(d[:, flat], 0), np.flatnonzero(flat)]
            N[ids] = m / np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
            if self.holes[int(i)]:
                c, out = map(np.array, zip(*(s.inside(V[ids]) for s in self.holes[int(i)])))
                deep = c.max(0)
                # entre dos ojos hay empate: cuentan los dos o se perdería la simetría
                m = (out * (c > deep - 1e-6 * size)[:, :, None]).sum(0)
                m /= np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None]
                cut = deep > D[ids]
                D[ids[cut]], N[ids[cut]] = deep[cut], m[cut]
        return D, N

    def _webbed(self, P, i):
        """Fuerza de la membrana en cada punto: entera junto a la ramificación y nula
        más allá, donde las ramas ya van por separado."""
        k = self.fork.get(i, -1)
        if not self.web or k < 0:
            return np.zeros(len(P))
        far = np.linalg.norm(P - self.C[k], axis=1) / self.R[k]
        return self.web * np.clip((REACH - far) / (REACH - 1), 0, 1)

    def _segment(self, P, p, i):
        a, b, r1, r2 = self.C[p], self.C[i], self.R[p], self.R[i]
        L = float(np.linalg.norm(b - a))
        if L <= abs(r1 - r2) + 1e-9:
            s = np.full(len(P), 0.0 if r1 >= r2 else 1.0)
        else:
            u = (b - a) / L
            y = (P - a) @ u
            x = np.sqrt(np.maximum(((P - a) ** 2).sum(1) - y * y, 0))
            k = (r1 - r2) / L
            s = np.clip((y - x * k / np.sqrt(1 - k * k)) / L, 0, 1)
        v = P - (a + s[:, None] * (b - a))
        l = np.maximum(np.linalg.norm(v, axis=1), 1e-9)
        if self.round:
            return l - (r1 + (r2 - r1) * s), v / l[:, None]
        E = self.E[p] + s[:, None, None] * (self.E[i] - self.E[p])
        w = np.linalg.solve(E, v[..., None])[..., 0]
        k = np.maximum(np.linalg.norm(w, axis=1), 1e-9)
        n = np.linalg.solve(E, w[..., None])[..., 0]
        g = np.linalg.norm(n, axis=1)
        # distancia de primer orden, corregida con la radial lejos de la superficie
        return np.where(k > 1, (k - 1) * k / g, (k - 1) / k * l), n / g[:, None]


def _settle(V, F, own, near, smooth, rounds=4, repair=12):
    """Apoya la malla en las esferas y reparte los vértices sobre ellas. Donde una
    cara queda plegada, primero la abre."""
    a = np.concatenate([F.ravel(), np.roll(F, -1, 1).ravel()])
    b = np.concatenate([np.roll(F, -1, 1).ravel(), F.ravel()])
    deg = np.bincount(a, minlength=len(V))[:, None]

    def pull(V):
        return np.stack([np.bincount(a, V[b, k], len(V)) for k in range(3)], 1) / deg - V

    def folded(V, n):
        P = V[F]
        m = n[F].sum(1)
        bad = np.zeros(len(F), bool)
        for k in range(4):
            c = np.cross(P[:, (k + 1) % 4] - P[:, k], P[:, k - 1] - P[:, k])
            size = np.linalg.norm(c, axis=1) * np.linalg.norm(m, axis=1)
            bad |= (c * m).sum(1) < .05 * size
        w = np.zeros(len(V))
        w[F[bad].ravel()] = 1
        return w
    for step in range(rounds + repair):
        d, n = near.nearest(V, own)
        V = V - d[:, None] * n
        g = pull(V)
        flat = .5 * (g - (g * n).sum(1)[:, None] * n)
        if step < rounds:
            V = V + flat
            continue
        w = folded(V, n)
        if not w.any():
            break
        for _ in range(2):          # abre también lo que rodea al pliegue
            w = np.maximum(w, np.bincount(a, w[b], len(V)) / deg[:, 0])
        V = V + w[:, None] * (.9 * g)
    d, n = near.nearest(V, own)
    V = V - d[:, None] * n
    for _ in range(smooth):
        V = V + .5 * pull(V)
        V = V - .5 * pull(V)
    return V
