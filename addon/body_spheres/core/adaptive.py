# SPDX-License-Identifier: MIT
"""Piel ligera: de las esferas a una malla de quads que sigue su estructura.

1. Jaula. Cada esfera de la que salen varias ramas es una caja; cada rama nace
   de una cara distinta y avanza con anillos de cuatro lados hasta su punta.
2. Densidad. Cada nivel divide cada cara en cuatro (Catmull-Clark) y vuelve a
   apoyar los vértices sobre las esferas.

Un vértice solo mira las esferas vecinas en el árbol, no las que tenga cerca en
el espacio: dos dedos o dos muslos juntos nunca se funden."""
import heapq
import itertools

import numpy as np

from .rotation import FLIP, qarc, qmat

MAX_SPLIT = 5           # divisiones por lado de una caja
SOFT, FILLET = .05, .08 # pliegues entre ramas: anchura y relleno, en radios
WEB = .22, .55          # lo que añade el relleno al máximo
REACH = 1.7             # hasta dónde llega, en radios de la esfera ramificada
CORNER, TURN = .3, .2   # por debajo, una cara cuenta como plegada: esquina y giro
OPEN = 30, 12           # intentos de abrir pliegues: primer nivel y siguientes
RIM = 1.1               # hasta dónde llega el borde de una cuenca, en radios de ella
EDGE = .5               # cuánto se abre un pliegue en ese borde
SLACK = .03             # lo que puede separarse un vértice suelto, en radios
HARD = 2                # lo que pesa de más una cara vuelta del revés
LAST = 25               # pasadas del último repaso, solo en esas caras
WIDE = .12, .05         # y lo que se separan sus vértices: primer nivel y siguientes
STALL = 5               # intentos seguidos sin mejorar antes de dejarlo
LINE = .25              # a qué distancia del eje se da por atravesada, en radios
SPREAD = 2              # lo que penaliza no llegar a COVER
FIT = .5                # lo que penaliza una celda más estrecha que su rama
EPS = 1e-7              # desempata sin que decida el redondeo
COVER = .5              # lo mínimo que han de cubrir las caras libres de una caja
BLUR = 4                # pasadas que reparten el empuje de una zona suelta


def adaptive_mesh(tree, density=3, spans=1.0, smooth=1, web=0.0):
    """Vértices, quads y esfera a la que pertenece cada vértice.
    `density`: 1 es la jaula; cada nivel multiplica las caras por cuatro.
    `spans`: cantidad de anillos entre esferas.
    `web`: relleno en axilas, ingles y dedos, de 0 a 1."""
    cage = _Cage(tree, spans)
    V, F, own = np.array(cage.V), np.array(cage.F), np.array(cage.own)
    rank = _rank(tree)
    near = _Envelope(tree, web)
    loose, levels = np.zeros(len(V)), []
    twin = cage.twins()
    for _ in range(density - 1):
        V, F, own, spread, twin = _subdivide(V, F, own, rank, twin)
        levels.append(_Level(F, spread))
        V, loose = _settle(V, own, near, smooth, spread(loose), levels)
        if twin is not None:        # los redondeos no deben separar los dos lados
            V, loose = (V + V[twin] * FLIP) / 2, (loose + loose[twin]) / 2
    return _add_loose(tree, density, V, F, own)


def _add_loose(tree, density, V, F, own):
    """Añade las piezas sueltas (ojos, placas), que no se funden con la piel: cada una es
    un cubo dividido como el resto y llevado a su forma."""
    ids = np.flatnonzero(tree.V == 2)
    if not len(ids):
        return V, F, own
    P = np.array(list(itertools.product((-1.0, 1.0), repeat=3))) / np.sqrt(3)
    Q = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    one = np.zeros(len(P), int)
    for _ in range(density - 1):
        P, Q, one = _subdivide(P, Q, one, one[:1])[:3]
        P = P / _length(P)[:, None]
    E, n = tree.shapes(), len(V)
    return (np.concatenate([V] + [tree.C[i] + P @ E[i].T for i in ids]),
            np.concatenate([F] + [Q + n + k * len(P) for k in range(len(ids))]),
            np.concatenate([own] + [np.full(len(P), i) for i in ids]))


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
def _in_line(tree):
    """Copia en la que una rama que atraviesa a una hermana sale de ella. Si las dos
    salieran del mismo sitio en paralelo, sus celdas quedarían una encima de otra."""
    t = tree.copy()
    todo = [int(r) for r in np.flatnonzero(t.P < 0)]
    while todo:
        p = todo.pop()
        kids = t.links_from(p)
        new = {}
        for b in kids:
            to = t.C[b] - t.C[p]
            far = float(np.linalg.norm(to))
            best = 0.0
            for a in kids:
                # una central no puede salir de una lateral: ¿de cuál de las dos?
                if a == b or t.is_central(b) and not t.is_central(a):
                    continue
                co = t.C[a] - t.C[p]
                along = float(co @ to) / max(far, 1e-9)
                off = np.sqrt(max(float(co @ co) - along ** 2, 0))
                if best < along < far - LINE * t.R[b] and off < LINE * t.R[a]:
                    best, new[b] = along, a
        for b, a in new.items():
            t.P[b] = a
        todo.extend(t.links_from(p))
    return t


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
        # media de los vecinos de cada vértice, como matriz
        near = np.zeros((len(grid), len(grid)))
        near[self.cells, np.roll(self.cells, -1, 1)] = 1
        near = np.maximum(near, near.T)
        self.mean = near / near.sum(1)[:, None]


_LAYOUTS = {}


def _assign(cost):
    """Reparte ramas (filas) entre celdas (columnas) sin repetir y con el menor coste
    total: método húngaro, una rama cada vez."""
    n, m = cost.shape
    pick = cost.argmin(1)
    if len(set(pick.tolist())) < n:         # dos quieren la misma: hay que repartir
        u, v = np.zeros(n + 1), np.zeros(m + 1)
        row = np.full(m + 1, n)             # rama de cada celda; n es ninguna
        for i in range(n):
            row[m], j = i, m
            low, back = np.full(m, np.inf), np.full(m, m)
            done = np.zeros(m + 1, bool)
            while row[j] < n:
                done[j] = True
                free = ~done[:m]
                now = cost[row[j]] - u[row[j]] - v[:m]
                better = free & (now < low)
                low[better], back[better] = now[better], j
                k = int(np.argmin(np.where(free, low, np.inf)))
                step = low[k]
                u[row[done]] += step
                v[done] -= step
                low[free] -= step
                j = k
            while j != m:                   # deshace el camino
                row[j], j = row[back[j]], back[j]
            row[m] = n
        cells = np.flatnonzero(row[:m] < n)
        pick[row[cells]] = cells
    return pick.tolist(), float(cost[np.arange(n), pick].sum())


class _Cage:
    def __init__(self, tree, spans):
        self.t, self.spans = _in_line(tree), max(spans, 1e-3)
        self.E = tree.shapes()
        self.R = np.cbrt(np.linalg.det(self.E))
        self.sym = tree.is_symmetric()
        self.holes = sockets(tree, self.R)
        self.V, self.F, self.own = [], [], []
        self.twin = {}          # vértice creado y su reflejo
        for root in np.flatnonzero(tree.P < 0):
            if not tree.V[root]:
                self._box(int(root), None, None)

    def twins(self):
        """Reflejo de cada vértice, o None si la figura no es simétrica."""
        if not self.sym or len(self.twin) < len(self.V):
            return None
        return np.array([self.twin[k] for k in range(len(self.V))])

    def _follow(self, old, new):
        """Un anillo central se refleja en sí mismo igual que el anterior."""
        if all(self.twin.get(k) in old for k in old):
            self.twin.update({b: new[old.index(self.twin[a])] for a, b in zip(old, new)})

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
        self._follow(ring, new)
        return new

    def _hole(self, i, k, cell):
        """Hunde una cara de la caja: borde, pared y fondo de la cuenca."""
        s = self.holes[i][k]
        P = np.array([self.V[x] for x in cell]) - self.t.C[i]
        e = [_unit(p - s.d * (p @ s.d)) for p in P]
        wall = self._add(k, [s.center + s.r * x for x in e])
        self._bridge(cell, wall)
        self._follow(cell, wall)
        base = self._add(k, [s.center + s.r * (.7 * x - .7 * s.d) for x in e])
        self._bridge(wall, base)
        self._follow(wall, base)
        self.F.append(tuple(base))

    # -- cajas
    def _box(self, i, ring, u, E=None):
        t = self.t
        kids = self._sorted(t.links_from(i))
        central = t.is_central(i)
        dirs = [_unit(t.C[k] - t.C[i]) for k in kids]
        size = [min(self.R[k], self.R[i]) / self.R[i] for k in kids]
        holes = self.holes.get(i, {})
        holes = {k: holes[k] for k in self._sorted(holes)}
        dirs += [s.d for s in holes.values()]
        size += [s.r / self.R[i] for s in holes.values()]
        grown = kids + list(holes)
        if ring is not None:
            dirs.append(-u)
            size.append(1.0)
        axes = self._axes(i, kids, u, E)
        half = self.sym and central
        # de cada par se construye la rama del lado +X; la otra sale por reflejo
        side = [0 if not half or t.is_central(k) else 1 if self._leads(k) else -1 for k in grown]
        twin = [grown.index(t.pair(k)) if s < 0 else -1 for k, s in zip(grown, side)]
        if ring is not None:
            side.append(0)
            twin.append(-1)
        dirs = np.array(dirs).reshape(-1, 3)
        # al arrastrar una esfera casi todas las cajas siguen igual: se recuerdan
        key = (dirs.tobytes(), tuple(map(float, size)), tuple((f.tobytes(), x) for f, x in axes),
               half, tuple(side))
        if key not in _LAYOUTS:
            if len(_LAYOUTS) >= 2000:
                _LAYOUTS.clear()
            _LAYOUTS[key] = self._layout(dirs, size, axes, half, side, twin)
        box, pick, P = _LAYOUTS[key]
        ids = np.array(self._add(i, [t.C[i] + self.E[i] @ p for p in P]))
        if half:
            self.twin.update(zip(ids.tolist(), ids[box.flip].tolist()))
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
        self.twin.update({k: k - v0 + v1 for k in range(v0, v1)})
        self.twin.update({k - v0 + v1: k for k in range(v0, v1)})
        move = lambda x: shared[x] if x < v0 else x - v0 + v1
        self.V.extend([v * FLIP for v in self.V[v0:v1]])
        self.own.extend([int(M[k]) for k in self.own[v0:v1]])
        self.F.extend([tuple(move(x) for x in f[::-1]) for f in self.F[f0:]])

    def _leads(self, k):
        """¿Es k la esfera de su par que está en el lado +X?"""
        j = self.t.pair(k)
        return (self.t.C[k][0], -k) > (self.t.C[j][0], -j)

    def _sorted(self, ids):
        """Orden que depende de la forma y no de cuándo se creó cada esfera."""
        return sorted(ids, key=lambda k: (-self.R[k], *self.t.C[k] * FLIP))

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

    def _layout(self, dirs, size, axes, half, side, twin):
        """Caja más sencilla en la que cada rama tiene una celda en su dirección y las
        celdas libres cubren el resto de la esfera. Con sus ramas y sus vértices."""
        top = MAX_SPLIT if len(dirs) > 5 else 3
        # De mejor a peor: cada caja espera con lo menos que puede costar, y solo se
        # sigue calculando la que va en cabeza. La primera que llega entera es la mejor.
        queue = []
        for k, n in enumerate(itertools.product(range(1, top + 1), repeat=3)):
            cells = 2 * (n[0] * n[1] + n[1] * n[2] + n[0] * n[2])
            if cells >= len(dirs):
                queue += [(.012 * cells + extra + EPS * (len(axes) * k + j), k, j, n, None)
                          for j, (_, extra) in enumerate(axes)]
        heapq.heapify(queue)
        # hasta dónde puede abrirse el borde de cada celda sin chocar con otra rama
        gap = np.arccos(np.clip(dirs @ dirs.T, -1, 1))
        np.fill_diagonal(gap, np.pi)
        wide = np.minimum(np.arcsin(np.minimum(size, .82)),
                          np.maximum(.56 * gap.min(1, initial=np.pi), .12))
        while True:
            total, k, j, n, found = heapq.heappop(queue)
            box, frame = _Box(n), axes[j][0]
            if found is None:
                pick, cost = self._share(box, 1 - dirs @ frame.T @ box.centers.T, half, side, twin)
                total, found = total + cost, (pick,)
            elif len(found) == 1:       # las celdas con rama ya dicen si caben
                P, free = self._place(box, frame, found[0], dirs, wide, half)
                total += FIT * self._squeezed(box, found[0], P, dirs, size)
                found = found[0], P, free
            elif len(found) == 3:
                pick, P, free = found
                P = self._relax(box, P, free, half)
                total += SPREAD * max(COVER - self._covers(box, pick, P), 0)
                found = pick, P
            else:
                return box, *found
            heapq.heappush(queue, (total, k, j, n, found))

    @staticmethod
    def _share(box, cost, half, side, twin):
        """Celda de cada rama y lo que se desvían en total."""
        cost = cost + EPS * np.outer(1 + np.arange(len(cost)), np.arange(cost.shape[1]))
        if not half:
            return _assign(cost) if len(cost) else ([], 0.0)
        x = box.centers[:, 0]
        for k, s in enumerate(side):
            cost[k, (np.abs(x) > 1e-9) if s == 0 else (x * s < 1e-9)] = 50
        keep = [k for k, s in enumerate(side) if s >= 0]
        # cada par ocupa dos celdas simétricas: se reparte un lado, que cuenta doble para
        # pesar lo mismo que en una caja sin simetría
        twice = np.array([1 + (side[k] > 0) for k in keep]).reshape(-1, 1)
        part, total = _assign(cost[keep] * twice) if keep else ([], 0.0)
        pick = [0] * len(side)
        for k, c in zip(keep, part):
            pick[k] = c
        for k, s in enumerate(side):
            if s < 0:
                pick[k] = int(box.cell_flip[pick[twin[k]]])
        return pick, total

    @staticmethod
    def _covers(box, pick, P):
        """Lo bien que mira hacia fuera la peor celda libre: 1 si es pequeña; cerca de 0
        si ha de tapar media esfera, y al apoyarla se hundiría."""
        free = np.setdiff1d(np.arange(len(box.cells)), pick)
        if not len(free):
            return 1.0
        q = P[box.cells[free]]
        n = _cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        out = np.einsum('ij,ij->i', q.mean(1), n) / np.maximum(_length(n), 1e-9)
        return float(out.min())

    @staticmethod
    def _squeezed(box, pick, P, dirs, size):
        """Lo que les falta a las celdas para rodear a sus ramas: 0 si caben; 1 por cada
        una con un lado que pasa por su eje, desde donde la piel puede caer al revés."""
        if not len(pick):
            return 0.0
        q = P[box.cells[pick]]
        room = np.full(len(pick), np.inf)
        for k in range(4):
            n = _cross(q[:, k], q[:, (k + 1) % 4])
            n /= np.maximum(_length(n), 1e-9)[:, None]
            room = np.minimum(room, np.einsum('ij,ij->i', n, dirs))
        need = np.minimum(size, .82) / np.sqrt(2)
        return float(np.clip(1 - room / need, 0, 2).sum())

    @staticmethod
    def _place(box, frame, pick, dirs, wide, half):
        """Direcciones de los vértices de la caja, con las celdas de las ramas centradas
        en ellas, y cuáles quedan libres."""
        P = box.dirs @ frame
        if not len(pick):
            return P, np.ones(len(P), bool)
        cells = box.cells[pick]
        q = P[cells]
        m = q.mean(1)
        m /= np.maximum(_length(m), 1e-12)[:, None]
        # giro que lleva el centro de cada celda a su rama, aplicado a sus esquinas
        c = np.einsum('ij,ij->i', m, dirs)
        axis = _cross(m, dirs)
        back = c < -1 + 1e-6
        for k in np.flatnonzero(back):      # al contrario: media vuelta
            q[k] = q[k] @ qmat(qarc(m[k], dirs[k])).T
            c[k], axis[k] = 1, 0
        axis = np.repeat(axis[:, None], 4, 1)
        e = (q * c[:, None, None] + _cross(axis, q)
             + axis * (np.einsum('ijk,ijk->ij', axis, q) / (1 + c)[:, None])[..., None])
        d = dirs[:, None]
        e -= np.einsum('ijk,ik->ij', e, dirs)[..., None] * d
        e /= np.maximum(_length(e), 1e-9)[..., None]
        goal = np.cos(wide)[:, None, None] * d + np.sin(wide)[:, None, None] * e
        acc = np.zeros_like(P)
        np.add.at(acc, cells.ravel(), goal.reshape(-1, 3))
        free = np.ones(len(P), bool)
        free[cells.ravel()] = False
        P[~free] = acc[~free]
        P /= np.maximum(_length(P), 1e-9)[:, None]
        return (P + P[box.flip] * FLIP) / 2 if half else P, free

    @staticmethod
    def _relax(box, P, free, half):
        """Reparte los vértices libres entre los de las ramas."""
        if free.any():
            P = P.copy()
            mean = box.mean[free]
            base, link = 2 * P[free] + mean[:, ~free] @ P[~free], mean[:, free]
            Q = P[free]
            for _ in range(40):
                Q = base + link @ Q
                Q /= np.sqrt((Q * Q).sum(1))[:, None]
            P[free] = Q
        return (P + P[box.flip] * FLIP) / 2 if half else P


# -- densidad ------------------------------------------------------------
def _subdivide(V, F, own, rank, twin=None):
    """Un paso de Catmull-Clark en una malla cerrada de quads. Devuelve también cómo
    repartir un dato de los vértices de antes entre los nuevos, y sus reflejos."""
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

    def spread(x):
        return np.concatenate([x, x[F].mean(1), (x[e0] + x[e1]) / 2])
    if twin is not None:
        t0, t1 = twin[e0], twin[e1]
        order = np.lexsort(np.sort(F, 1).T)
        mirror = np.empty(m, int)
        mirror[order] = np.lexsort(np.sort(twin[F], 1).T)
        twin = np.concatenate([twin, n + mirror, n + m + np.searchsorted(
            edge, np.minimum(t0, t1) * n + np.maximum(t0, t1))])
    return np.concatenate([vpoint, face, epoint]), G, own, spread, twin


class _Envelope:
    """Superficie de las esferas y sus tramos, vista desde cada esfera."""
    CHUNK = 40_000          # vértices por tanda: acota la memoria en densidades altas

    def __init__(self, tree, web=0.0):
        t = tree
        # relleno de cada ramificación: el de la figura, llevado hacia 0 o hacia 1
        self.web = np.where(t.F <= 1, web * t.F, web + (1 - web) * (np.minimum(t.F, 2) - 1))
        self.E, self.C = t.shapes(), t.C
        self.R = np.cbrt(np.linalg.det(self.E))
        self.round = bool(np.ptp(t.S, axis=1).max() < 1e-6) if len(t) else True
        n = len(t)
        kids = [t.links_from(i) for i in range(n)]
        ids, touch, pairs = {}, [set() for _ in range(n)], []
        for p, i in t.segments() + [(int(v), int(v)) for v in np.flatnonzero(t.V == 1)] + [
                (i, i) for i in range(n)]:
            ids[p, i] = len(pairs)
            pairs.append((p, i))
        for p, i in t.segments():
            touch[p].add(ids[p, i])
            touch[i].add(ids[p, i])
        for v in np.flatnonzero(t.V == 1):
            touch[int(t.P[v])].add(ids[int(v), int(v)])
        around = [[i] + kids[i] + ([int(t.P[i])] if t.P[i] >= 0 else []) for i in range(n)]
        near = [sorted(set().union(*(touch[j] for j in around[i]))) or [ids[i, i]] for i in range(n)]
        holes, found = [[] for _ in range(n)], []
        size = self.R.copy()
        # esfera ramificada cuyo relleno le toca
        fork = [next((k for k in (i, int(t.P[i])) if k >= 0 and len(kids[k]) > 1), -1)
                for i in range(n)]
        for i, group in sockets(t, self.R).items():
            for j in around[i]:
                holes[j] += range(len(found), len(found) + len(group))
            found += group.values()
            for v in group:         # la pared mira las mismas esferas que su borde
                near[v], holes[v], size[v] = near[i], holes[i], self.R[i]
        self.size, self.fork = size, np.array(fork, int)
        self.pairs = np.array(pairs, int).reshape(-1, 2)
        self.near, self.holes = _Lists(near), _Lists(holes)
        self.hole = [np.array([getattr(s, k) for s in found]) for k in ('center', 'd', 'r')]

    def nearest(self, V, own):
        """Distancia y dirección de salida en cada vértice. En el pliegue entre dos
        ramas las direcciones se mezclan y la superficie sube un poco: ahí la malla
        pasa de una a otra sin arrugarse."""
        D, N = np.empty(len(V)), np.empty_like(V)
        for k in range(0, len(V), self.CHUNK):
            part = slice(k, k + self.CHUNK)
            D[part], N[part] = self._nearest(V[part], own[part])
        return D, N

    def _nearest(self, V, own):
        at, seg, first = self.near.expand(own)      # cada vértice con cada tramo que mira
        d, n = self._segment(V[at], *self.pairs[seg].T)
        low = np.minimum.reduceat(d, first)
        size, web = self.size[own], self._webbed(V, own)
        w = np.exp((low[at] - d) / ((SOFT + WEB[0] * web) * size)[at])
        m = _sums(n * w[:, None], first) / np.add.reduceat(w, first)[:, None]
        l = _length(m)
        D = low - (FILLET + WEB[1] * web) * size * (1 - l)
        flat = l < .05
        if flat.any():              # direcciones opuestas: manda la primera más cercana
            hit = np.flatnonzero(d == low[at])
            m[flat] = n[hit[np.searchsorted(at[hit], np.flatnonzero(flat))]]
            l = _length(m)
        N = m / np.maximum(l, 1e-9)[:, None]
        some = np.flatnonzero(self.holes.count[own])
        if len(some):
            at, h, first = self.holes.expand(own[some])
            c, out = _socket_depth(V[some[at]], *(x[h] for x in self.hole))
            deep = np.maximum.reduceat(c, first)
            # entre dos ojos hay empate: cuentan los dos o se perdería la simetría
            tie = c > (deep - 1e-6 * size[some])[at]
            m = _sums(out * tie[:, None], first)
            m /= np.maximum(_length(m), 1e-9)[:, None]
            cut = deep > D[some]
            D[some[cut]], N[some[cut]] = deep[cut], m[cut]
        return D, N

    def by_socket(self, V, own):
        """Vértices dentro o al borde de una cuenca."""
        out = np.zeros(len(V), bool)
        some = np.flatnonzero(self.holes.count[own])
        if len(some):
            at, h, first = self.holes.expand(own[some])
            c, _, r = self.hole
            far = _length(V[some[at]] - c[h]) / r[h]
            out[some] = np.minimum.reduceat(far, first) < RIM
        return out

    def _webbed(self, P, own):
        """Fuerza del relleno en cada punto: entera junto a la ramificación y nula
        más allá, donde las ramas ya van por separado."""
        k = self.fork[own]
        if not self.web.any():
            return np.zeros(len(P))
        far = _length(P - self.C[k]) / self.R[k]
        return np.where(k < 0, 0, self.web[k] * np.clip((REACH - far) / (REACH - 1), 0, 1))

    def _segment(self, P, p, i):
        """Distancia y salida de cada punto respecto a su tramo p→i."""
        r1, r2, v = self.R[p], self.R[i], P - self.C[p]
        ba = self.C[i] - self.C[p]
        L = _length(ba)
        inside = L <= np.abs(r1 - r2) + 1e-9 * np.maximum(r1, r2)     # una esfera tapa a la otra
        far = np.where(inside, 1, L)
        y = np.einsum('ij,ij->i', v, ba) / far
        x = np.sqrt(np.maximum(np.einsum('ij,ij->i', v, v) - y * y, 0))
        k = np.where(inside, 0, (r1 - r2) / far)
        s = np.where(inside, r1 < r2, np.clip((y - x * k / np.sqrt(1 - k * k)) / far, 0, 1))
        v = v - s[:, None] * ba
        l = np.maximum(_length(v), 1e-9 * np.maximum(r1, r2))
        if self.round:
            return l - (r1 + (r2 - r1) * s), v / l[:, None]
        E = self.E[p] + s[:, None, None] * (self.E[i] - self.E[p])
        w = np.linalg.solve(E, v[..., None])[..., 0]
        k = np.maximum(_length(w), 1e-9)
        n = np.linalg.solve(E, w[..., None])[..., 0]
        g = np.maximum(_length(n), 1e-300)
        # distancia de primer orden, corregida con la radial lejos de la superficie
        return np.where(k > 1, (k - 1) * k / g, (k - 1) / k * l), n / g[:, None]


class _Lists:
    """Listas de distinto largo, una por esfera, para recorrerlas sin bucles."""

    def __init__(self, lists):
        self.count = np.array([len(x) for x in lists], int)
        self.start = np.cumsum(self.count) - self.count
        self.flat = np.array([k for x in lists for k in x], int)

    def expand(self, own):
        """Posición en `own`, elemento de su lista y dónde empieza cada tanda."""
        count = self.count[own]
        first = np.cumsum(count) - count
        at = np.repeat(np.arange(len(own)), count)
        return at, self.flat[self.start[own][at] + np.arange(len(at)) - first[at]], first


def _length(v):
    return np.sqrt(np.einsum('...j,...j->...', v, v))


def _sums(x, first):
    return np.add.reduceat(x, first, axis=0)


def _socket_depth(P, center, d, r):
    """Cuánto falta para salir de la cuenca por su pared, y hacia dónde."""
    v = P - center
    v = v - np.maximum(np.einsum('ij,ij->i', v, d), 0)[:, None] * d
    l = np.maximum(_length(v), 1e-9 * r)
    return r - l, -v / l[:, None]


class _Level:
    """Vecindad y forma de las caras de la malla en un nivel de densidad."""

    def __init__(self, F, spread):
        self.F, self.spread = F, spread
        after, n = np.roll(F, -1, 1).ravel(), int(F.max()) + 1
        self.a = np.concatenate([F.ravel(), after])
        self.b = np.concatenate([after, F.ravel()])
        self.n, self.deg = n, np.bincount(self.a, minlength=n)

    def mean(self, x):
        """Media de los vecinos de cada vértice."""
        if x.ndim == 1:
            return np.bincount(self.a, x[self.b], self.n) / self.deg
        return np.stack([self.mean(x[:, k]) for k in range(x.shape[1])], 1)

    def folded(self, V):
        """De 0 a 1, lo plegada que está cada cara: con una esquina hundida o girada
        respecto a las de alrededor."""
        F = self.F
        P = V[F]
        N = _cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])
        N /= np.maximum(_length(N), 1e-300)[:, None]
        e = np.roll(P, -1, 1) - P
        L = np.sqrt(np.einsum('ijk,ijk->ij', e, e))
        corner = np.min([np.einsum('ij,ij->i', _cross(e[:, k], -e[:, k - 1]), N)
                         / np.maximum(L[:, k] * L[:, k - 1], 1e-300) for k in range(4)], 0)
        M = np.stack([np.bincount(F.ravel(), np.repeat(N[:, k], 4), self.n) for k in range(3)], 1)
        M /= np.maximum(_length(M), 1e-300)[:, None]
        turn = np.einsum('ijk,ik->ij', M[F], N).min(1)
        return np.clip(np.maximum(1 - corner / CORNER, 1 - turn / TURN), 0, 1)


def _cross(a, b):
    out = np.empty(np.broadcast_shapes(a.shape, b.shape))
    x, y, z = a[..., 0], a[..., 1], a[..., 2]
    u, v, w = b[..., 0], b[..., 1], b[..., 2]
    out[..., 0], out[..., 1], out[..., 2] = y * w - z * v, z * u - x * w, x * v - y * u
    return out


def _settle(V, own, near, smooth, loose, levels, rounds=4):
    """Apoya la malla en las esferas y reparte los vértices sobre ellas.

    Donde no caben todos, la malla se pliega. Esos vértices quedan sueltos (`loose`, de
    0 a 1): en vez de apoyarse uno a uno se mueven en bloque con los de alrededor, y así
    la zona conserva su volumen sin volver a plegarse. Los niveles siguientes lo heredan."""
    mesh = levels[-1]

    def block(D):
        """Desplazamiento suavizado en la malla gruesa, para que abarque lo mismo en
        todos los niveles, y repartido después en la fina."""
        base = levels[0]
        D = D[:base.n]
        for _ in range(BLUR):
            D = base.mean(D)
        for level in levels[1:]:
            D = level.spread(D)
        return D

    def lay(V, loose, only=None):
        D, N = np.zeros_like(V), np.zeros_like(V)
        ids = slice(None) if only is None else only
        d, N[ids] = near.nearest(V[ids], own[ids])
        D[ids] = -d[:, None] * N[ids]
        if loose.any():
            D += loose[:, None] * (block(D) - D)
            # suelto, pero sin separarse de las esferas más de lo que se nota
            U = V[ids] + D[ids]
            d, n = near.nearest(U, own[ids])
            room = SLACK * near.size[own[ids]] * loose[ids]
            D[ids] -= (d - np.clip(d, -room, room))[:, None] * n
        return V + D, N
    for _ in range(rounds):
        V, N = lay(V, loose)
        g = mesh.mean(V) - V
        V = V + .5 * (g - ((1 - loose) * np.einsum('ij,ij->i', g, N))[:, None] * N)
    V, _ = lay(V, loose)
    for _ in range(smooth):
        V = V + .5 * (mesh.mean(V) - V)
        V = V - .5 * (mesh.mean(V) - V)
    rim = near.by_socket(V, own)    # ahí el filo es la forma: se deja como está
    best, since = np.inf, 0
    kept, fewest = (V, loose), np.inf
    for _ in range(OPEN[0] if len(levels) == 1 else OPEN[1]):
        bad = mesh.folded(V)
        total = float(bad.sum())
        worst = total + HARD * float((bad >= 1).sum())
        if worst < fewest:
            kept, fewest = (V, loose), worst
        best, since = (total, 0) if total < .97 * best else (best, since + 1)
        if not total or since > STALL:
            break                   # ya no mejora
        w = np.zeros(len(V))
        np.maximum.at(w, mesh.F.ravel(), np.repeat(bad, 4))
        for _ in range(2):          # abre también lo que rodea al pliegue
            w = np.maximum(w, mesh.mean(w))
        w[rim] *= EDGE
        loose = np.minimum(loose + .3 * w, 1)
        free = np.flatnonzero(loose)
        U, _ = lay(V + .8 * w[:, None] * (mesh.mean(V) - V), loose, free)
        V = V.copy()
        V[free] = U[free]
    V, loose = kept
    # Último repaso, solo en las que siguen del revés. En el primer nivel hay más holgura:
    # las caras son grandes, no se nota, y los siguientes vuelven a apoyarse.
    wrong = mesh.folded(V) >= 1
    if not wrong.any():
        return kept
    ids = np.unique(mesh.F[wrong])
    for _ in range(3):                      # basta con su entorno
        ids = np.unique(mesh.F[np.isin(mesh.F, ids).any(1)])
    faces = np.flatnonzero(np.isin(mesh.F, ids).any(1))
    ids, F = np.unique(mesh.F[faces], return_inverse=True)
    part = _Level(F.reshape(-1, 4), None)
    P, own, wrong = V[ids], own[ids], wrong[faces]
    left, since = wrong.sum(), 0
    for _ in range(LAST):
        move = np.unique(part.F[wrong])
        U = P[move] + .6 * (part.mean(P)[move] - P[move])
        d, n = near.nearest(U, own[move])
        room = WIDE[len(levels) > 1] * near.size[own[move]]
        P = P.copy()
        P[move] = U - (d - np.clip(d, -room, room))[:, None] * n
        wrong = part.folded(P) >= 1
        since += 1
        if wrong.sum() < left:
            left, since = wrong.sum(), 0
            V = V.copy()
            V[ids] = P
            kept = V, loose
        if not wrong.any() or since > STALL:
            break
    return kept
