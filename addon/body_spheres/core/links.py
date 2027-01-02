# SPDX-License-Identifier: MIT
"""Agrupa los tramos en cadenas continuas."""
import numpy as np


class Links:
    """Agrupa los tramos en cadenas continuas (tronco, cada pata, cada dedo).

    Dentro de una cadena la forma pasa de una esfera a la siguiente. Una cadena
    que nace en el costado de otra empieza con su propio grosor, no con el del
    padre, y se funde con ella con un único radio."""

    def __init__(self):
        self.segs, self.Ea, self.Eb = [], [], []
        self.chain, self.parent, self.start = [], [-1], [0.0]
        self.fold = [1.0]       # pliegue de cada cadena con la suya
        self.node = [-1]        # esfera donde nace cada cadena
        self.carve = []         # volúmenes que hunden: (centro, E, tamaño, esfera)
        self.loose = []         # piezas aparte: (centro, E, índice)
        self.joins = []

    def reach(self, blend):
        """Radio con el que cada cadena se funde con la suya."""
        return [np.float32(1.3 * blend * r * f) for r, f in zip(self.start, self.fold)]

    @classmethod
    def build(cls, tree, E, limbs=False):
        """`limbs`: las extremidades nacen siempre del tronco, sin unirse entre
        sí en la raíz por muy abiertas que estén."""
        self = cls()
        C, size = tree.C, np.cbrt(np.linalg.det(E))
        entering, home = {}, {}

        def seg(p, i, chain, Ea):
            self.segs.append((p, i))
            self.Ea.append(Ea)
            self.Eb.append(E[i])
            self.chain.append(chain)
            entering[i] = len(self.segs) - 1
            return len(self.segs) - 1

        def unit(p, i):
            d = C[i] - C[p]
            return d / max(np.linalg.norm(d), 1e-9)

        def pick(cands):
            """El más recto; en empate (dos lados simétricos), ninguno."""
            cands.sort(key=lambda x: -x[0])
            if not cands or (len(cands) > 1 and cands[0][0] - cands[1][0] < 1e-5):
                return None
            return cands[0]

        def main_of(kids):
            """Hijos por los que puede seguir la cadena. Una rama que solo ensancha a su
            padre, con todas sus esferas unidas a él, no la corta."""
            return [k for k in kids if any(tree.J[x][0] != -2 for x in tree.branch(k))] or kids

        for root in np.flatnonzero(tree.P < 0):
            root = int(root)
            kids = tree.links_from(root)
            if len(self.segs):          # otra raíz: figura suelta
                self.parent.append(-1)
                self.start.append(0.0)
                self.fold.append(1.0)
                self.node.append(-1)
            main = len(self.parent) - 1
            home[root] = main
            ways = main_of(kids)
            pair = pick([(-float(unit(root, x) @ unit(root, y)), x, y)
                         for x in ways for y in ways if x < y
                         and min(size[x], size[y]) > 0.4 * size[root]])
            trunk = [k for k in ways if tree.T[k] == tree.T[root]]
            if (limbs and pair and len(trunk) == 1 and int(tree.M[pair[1]]) == pair[2]
                    and tree.T[pair[1]] != tree.T[root]):
                pair = None
            through = []
            if len(ways) == 1:
                through = ways
            elif pair and pair[0] > 0.2:
                through = list(pair[1:])
            elif len(trunk) == 1:
                # el tronco sigue al tronco; las patas nacen de su costado
                through = trunk
            else:
                seg(root, root, main, E[root])
            ks = [seg(root, i, main, E[root]) for i in through]
            if len(ks) == 2:
                self.joins.append((ks[0], ks[1], True, pair[0]))
            stack = [(root, main, set(through))] + [(i, main, None) for i in through]
            while stack:
                m, ch, done = stack.pop()
                kids = tree.links_from(m)
                for k in list(kids):
                    # junta marcada en una parte nueva: apoya sin cono de unión
                    if tree.J[k][0] > 0 and tree.T[k] == 'head' != tree.T[m] and k not in (done or ()):
                        kids.remove(k)
                        self.parent.append(ch)
                        self.start.append(min(size[k], size[m]) * .5)
                        self.fold.append(1.0)
                        self.node.append(-1)
                        seg(k, k, len(self.parent) - 1, E[k])
                        stack.append((k, len(self.parent) - 1, None))
                if done is None:
                    done = set()
                    a = entering[m]
                    u = unit(tree.P[m], m) if tree.P[m] >= 0 else np.zeros(3)
                    ways = main_of(kids)
                    best = pick([(float(u @ unit(m, k)), k) for k in ways
                                 if len(ways) == 1 or size[k] > 0.4 * size[m]])
                    if best and (len(ways) == 1 or best[0] > 0.2):
                        k = best[1]
                        b = seg(m, k, ch, E[m])
                        self.joins.append((a, b, False, best[0]))
                        done.add(k)
                        stack.append((k, ch, None))
                for k in kids:
                    if k in done:
                        continue
                    self.parent.append(ch)
                    f = min(1.0, size[m] / size[k])
                    self.start.append(size[k] * f)
                    self.fold.append(float(tree.F[m]))
                    self.node.append(m)
                    new = len(self.parent) - 1
                    seg(m, k, new, E[k] * f)
                    stack.append((k, new, None))
        for v in np.flatnonzero(tree.V):
            v = int(v)
            h = int(tree.P[v])
            if tree.V[v] < 0:
                self.carve.append((C[v], E[v], float(size[v]), h))
                continue
            if tree.V[v] == 2:
                self.loose.append((C[v], E[v], v))
                continue
            self.parent.append(self.chain[entering[h]] if h in entering else home[h])
            self.start.append(0.4 * min(size[v], size[h]))
            self.fold.append(1.0)
            self.node.append(-1)
            seg(v, v, len(self.parent) - 1, E[v])
        return self
