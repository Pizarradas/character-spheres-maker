# SPDX-License-Identifier: MIT
"""Árbol de esferas: datos y edición."""
import numpy as np

from .links import Links
from .rotation import FLIP, QFLIP, qarc, qaxis, qframe, qmat, qmul


class Tree:
    """C: centros, R: radios, P: índice del padre (-1 raíz),
    M: simetría (-1 ninguna, i = central, j = pareja al otro lado),
    S: forma (ancho, fondo, largo), Q: orientación, T: parte del cuerpo,
    V: 0 esfera normal, 1 volumen que suma, -1 volumen que hunde,
    2 pieza aparte (ojos, nariz, dientes: ni se funde ni se hunde),
    J: junta del maniquí (corte: 0 auto, 1 sí, -1 no, -2 unida a su padre; arco),
    N: nombre del volumen, F: pliegue de las ramas que nacen aquí (0 marcado, 1 el de
    la figura, 2 muy suave), U: identidad, para reconocer la misma esfera después de
    editar (0 sin asignar). Un volumen cuelga de la esfera donde acaba su
    tramo: no crea tramo ni tiene hijos, pero sigue todos sus movimientos."""

    def __init__(self, C=(), R=(), P=(), M=(), S=None, Q=None, T=None, V=None, N=None,
                 J=None, F=None, U=None):
        self.C = np.array(C, dtype=float).reshape(-1, 3)
        self.R = np.array(R, dtype=float).reshape(-1)
        self.P = np.array(P, dtype=int).reshape(-1)
        self.M = np.array(M, dtype=int).reshape(-1)
        n = len(self.R)
        self.S = np.ones((n, 3)) if S is None else np.array(S, float).reshape(-1, 3)
        self.Q = (np.tile([1.0, 0, 0, 0], (n, 1)) if Q is None
                  else np.array(Q, float).reshape(-1, 4))
        self.T = [''] * n if T is None else list(T)
        self.V = np.zeros(n, int) if V is None else np.array(V, int).reshape(-1)
        self.N = [''] * n if N is None else list(N)
        self.J = np.zeros((n, 2)) if J is None else np.array(J, float).reshape(-1, 2)
        self.F = np.ones(n) if F is None else np.array(F, float).reshape(-1)
        self.U = np.zeros(n, int) if U is None else np.array(U, int).reshape(-1)

    def __len__(self):
        return len(self.R)

    def copy(self):
        return Tree(self.C, self.R, self.P, self.M, self.S, self.Q, self.T, self.V, self.N,
                    self.J, self.F, self.U)

    def _append(self, co, r, parent, mirror=-1, shape=(1, 1, 1), q=(1, 0, 0, 0), tag='',
                vol=0, name='', cut=(0, 0), fold=1.0):
        self.C = np.vstack([self.C, np.asarray(co, float)[None]])
        self.R = np.append(self.R, r)
        self.P = np.append(self.P, parent)
        self.M = np.append(self.M, mirror)
        self.S = np.vstack([self.S, np.asarray(shape, float)[None]])
        self.Q = np.vstack([self.Q, np.asarray(q, float)[None]])
        self.T.append(tag)
        self.V = np.append(self.V, vol)
        self.N.append(name)
        self.J = np.vstack([self.J, np.asarray(cut, float)[None]])
        self.F = np.append(self.F, fold)
        self.U = np.append(self.U, 0)
        return len(self.R) - 1

    def _append_mirror(self, i, parent):
        j = self._append(self.C[i] * FLIP, self.R[i], parent, i,
                         self.S[i], self.Q[i] * QFLIP, self.T[i], self.V[i], self.N[i],
                         self.J[i], self.F[i])
        self.M[i] = j
        return j

    def shapes(self):
        """Matrices de elipsoide: E @ (esfera unidad) + C."""
        m = qmat(self.Q)
        return (m * (self.S * self.R[:, None])[:, None, :]) @ np.swapaxes(m, 1, 2)

    def children(self, i):
        return [int(j) for j in np.flatnonzero(self.P == i)]

    def links_from(self, i):
        """Hijos que forman tramo, sin contar volúmenes."""
        return [j for j in self.children(i) if not self.V[j]]

    def host(self, i):
        """La propia esfera, o la que lleva el volumen i."""
        return int(self.P[i]) if self.V[i] else i

    def branch(self, i):
        out, stack = [], [i]
        while stack:
            j = stack.pop()
            out.append(j)
            stack.extend(self.children(j))
        return out

    def order(self):
        return [j for r in np.flatnonzero(self.P < 0) for j in self.branch(int(r))]

    def pair(self, i):
        """Índice de la pareja simétrica real, o -1."""
        m = int(self.M[i])
        return m if m not in (-1, i) else -1

    def is_central(self, i):
        return int(self.M[i]) == i

    def sides(self):
        """Lado de cada esfera: 1 (+X), -1 o 0 si es central. Se decide donde nace la
        extremidad y lo hereda toda ella: no depende de qué lado se modeló primero, ni
        cambia si una pose la cruza al otro."""
        out = np.zeros(len(self), int)
        for i in self.order():
            j, p = self.pair(i), int(self.P[i])
            if j >= 0:
                first = (self.C[i][0], -i) > (self.C[j][0], -j)
                out[i] = out[p] if p >= 0 and out[p] else 1 if first else -1
        return out

    def direction(self, i):
        """Dirección del tramo que llega a i (o el que sale, en la raíz)."""
        if self.P[i] >= 0:
            return self.C[i] - self.C[self.P[i]]
        for c in self.links_from(i):
            if self.T[c] == self.T[i]:
                return self.C[c] - self.C[i]
        return np.array([0.0, 0, 1])

    def frame(self, i):
        """Orientación natural de i: continúa la de su padre si es la misma
        parte, para que alas, orejas o aletas no se retuerzan entre esferas."""
        p = int(self.P[i])
        if p >= 0 and self.P[p] >= 0 and self.T[p] == self.T[i]:
            a, b = self.direction(p), self.direction(i)
            if min(np.linalg.norm(a), np.linalg.norm(b)) > 1e-9:
                return qmul(qarc(a, b), self.Q[p])
        return qframe(self.direction(i))

    # -- edición ---------------------------------------------------------
    def add(self, parent, co, r, sym, shape=(1, 1, 1), q=None, tag=None):
        co = np.array(co, float)
        parent = self.host(parent)
        tag = self.T[parent] if tag is None else tag

        def new():
            i = self._append(co, r, parent, -1, shape, (1, 0, 0, 0), tag)
            self.Q[i] = self.frame(i) if q is None else q
            return i
        if not sym:
            return new()
        if self.is_central(parent):
            if abs(co[0]) < 0.5 * r:
                co[0] = 0.0
                i = new()
                self.M[i] = i
                return i
            other = parent
        else:
            other = self.pair(parent)
            if other < 0:
                return new()
        i = new()
        self._append_mirror(i, other)
        return i

    def add_volume(self, host, co, r, sym, sign=1, shape=(1, 1, 1), q=None, name=''):
        """Volumen suelto pegado al tramo que llega a `host`."""
        host = self.host(host)
        co = np.array(co, float)
        q = self.Q[host] if q is None else q
        i = self._append(co, r, host, -1, shape, q, self.T[host], sign, name)
        if sym and self.is_central(host):
            if abs(co[0]) < 0.2 * r:
                self.M[i] = i
                self._mirror_edit([i])
            else:
                self._append_mirror(i, host)
        elif sym and self.pair(host) >= 0:
            self._append_mirror(i, self.pair(host))
        return i

    def insert(self, child, co, r, sym):
        """Inserta una esfera en el tramo padre→child."""
        parent = int(self.P[child])
        mchild = self.pair(child) if sym else -1
        co = np.array(co, float)
        if sym and self.is_central(child):
            co[0] = 0.0
        shape = (self.S[parent] + self.S[child]) / 2
        i = self._append(co, r, parent, -1, shape, self.Q[child], self.T[child])
        self.P[child] = i
        if sym and self.is_central(child):
            self.M[i] = i
        elif mchild >= 0:
            self.P[mchild] = self._append_mirror(i, int(self.P[mchild]))
        return i

    def support(self, i, sym):
        """Esferas de apoyo a los dos lados de una articulación, para que al
        doblarla conserve el grosor. Devuelve cuántas ha puesto en este lado."""
        kids = self.links_from(i)
        if self.P[i] < 0 or self.V[i] or len(kids) != 1:
            return 0
        made = 0
        for child, far in ((kids[0], kids[0]), (i, int(self.P[i]))):
            step = self.C[far] - self.C[i]
            L, gap = float(np.linalg.norm(step)), 1.1 * self.R[i]
            if L < 2 * gap:
                continue            # ya hay una esfera cerca
            f = gap / L
            self.insert(child, self.C[i] + step * f, self.R[i] * (1 - f) + self.R[far] * f, sym)
            made += 1
        return made

    def _remove(self, idx):
        idx = set(idx)
        keep = [k for k in range(len(self)) if k not in idx]
        remap = {-1: -1}
        remap.update({k: n for n, k in enumerate(keep)})
        self.C, self.R = self.C[keep], self.R[keep]
        self.S, self.Q = self.S[keep], self.Q[keep]
        self.T = [self.T[k] for k in keep]
        self.V = self.V[keep]
        self.N = [self.N[k] for k in keep]
        self.J = self.J[keep]
        self.F, self.U = self.F[keep], self.U[keep]
        self.P = np.array([remap.get(int(p), -1) for p in self.P[keep]], int)
        self.M = np.array([remap.get(int(m), -1) for m in self.M[keep]], int)
        return remap

    def delete(self, i, sym, branch=False):
        """Borra una esfera (los hijos se unen al padre) o su rama entera."""
        if self.P[i] < 0:
            return False
        targets = [i]
        if sym and self.pair(i) >= 0:
            targets.append(self.pair(i))
        if branch:
            self._remove([k for t in targets for k in self.branch(t)])
        else:
            for t in targets:
                self.P[self.P == t] = self.P[t]
            self._remove(targets)
        return True

    def without(self, tag):
        """Copia sin las ramas de una parte del cuerpo."""
        t = self.copy()
        ids = {k for i in range(len(t)) if t.T[i] == tag and t.P[i] >= 0
               for k in t.branch(i)}
        if ids:
            t._remove(ids)
        return t

    def only_spheres(self, sockets=False):
        """Copia sin achatar ninguna esfera y sin volúmenes ni piezas sueltas.
        `sockets`: conserva los volúmenes que hunden."""
        t = self.copy()
        t.S[:] = 1
        t.J[:] = 0
        loose = np.flatnonzero(t.V > 0 if sockets else t.V)
        if len(loose):
            t._remove(loose.tolist())
        return t

    def rounded(self, whole=()):
        """Copia hecha solo con esferas que conserva la silueta: donde había una forma
        alargada quedan tres esferas en fila, y un volumen que suma pasa a ser esfera
        hija. Las partes de `whole` se redondean sin partirlas."""
        t = self.copy()
        axes, m = self.R[:, None] * self.S, qmat(self.Q)
        t.R, t.S[:], t.Q[:] = np.cbrt(axes.prod(1)), 1, (1, 0, 0, 0)
        for i in np.flatnonzero(t.V == 1):
            t.V[i], t.J[i], t.N[i] = 0, (-2, 0), ''
        for i in range(len(self)):
            j = self.pair(i)
            if self.V[i] not in (0, 1) or self.T[i] in whole or 0 <= j < i:
                continue
            c, b, a = np.sort(axes[i])
            r = float(np.sqrt(b * c))
            if a - r < .25 * r:
                continue
            k = int(np.argmax(axes[i]))
            step = m[i][:, k] * (a - r)
            t.R[[i, j] if j >= 0 else i] = r
            central = self.is_central(i)
            if central and k == 0:
                t._append_mirror(t._append(t.C[i] + step, r, i, tag=t.T[i], cut=(-2, 0)), i)
                continue
            for d in (step, -step):
                n = t._append(t.C[i] + d, r, i, len(t) if central else -1, tag=t.T[i], cut=(-2, 0))
                if j >= 0:
                    t._append_mirror(n, j)
        return t

    def _mirror_edit(self, edited):
        done = set(edited)
        for k in edited:
            if self.is_central(k):
                self.C[k, 0] = 0.0
                q = self.Q[k] * (1, 1, 0, 0)
                n = np.linalg.norm(q)
                self.Q[k] = q / n if n > 1e-6 else (1, 0, 0, 0)
            else:
                m = self.pair(k)
                if m >= 0 and m not in done:
                    self.C[m] = self.C[k] * FLIP
                    self.R[m] = self.R[k]
                    self.S[m] = self.S[k]
                    self.Q[m] = self.Q[k] * QFLIP

    def symmetrize(self, positive=True):
        """Copia un lado sobre el otro. También crea las esferas que falten en
        el lado de destino y quita las que sobren."""
        side = {}       # el lado se decide por la rama, no por la pose
        for i in self.order():
            if self.is_central(i):
                continue
            p, j = int(self.P[i]), self.pair(i)
            if p in side:
                side[i] = side[p]
            elif j >= 0:
                side[i] = bool(self.C[i][0] >= self.C[j][0])
            elif abs(self.C[i][0]) < 0.5 * self.R[i]:
                self.M[i] = i
            else:
                side[i] = bool(self.C[i][0] > 0)
        src = [i for i in side if side[i] == positive]
        extra = [i for i in side if side[i] != positive and self.pair(i) < 0]
        for i in src:           # los padres van antes que los hijos
            p = int(self.P[i])
            other = self.pair(p) if p in side else p
            j = self.pair(i)
            if j < 0:
                self._append_mirror(i, other)
            else:
                self.P[j] = other
        self._mirror_edit([i for i in range(len(self)) if self.is_central(i)] + src)
        if extra:
            self._remove(extra)

    def move(self, i, delta, sym, branch=False):
        ids = self.branch(i) if branch else [i]
        delta = np.array(delta, float)
        if sym and self.is_central(i):
            delta[0] = 0.0
        if self.V[i]:
            self.C[i] += delta
        else:
            # los volúmenes acompañan a los tramos que cambian
            hosts = [i] if branch else [i] + self.links_from(i)
            ride = [(h, self.direction(h), self.C[self.P[h]].copy(),
                     [v for v in self.children(h) if self.V[v]])
                    for h in hosts if self.P[h] >= 0]
            self.C[ids] += delta
            if not branch and self.P[i] < 0:
                own = [v for v in self.children(i) if self.V[v]]
                self.C[own] += delta
                ids = ids + own
            for h, old, base, vols in ride:
                new = self.direction(h)
                l0, l1 = np.linalg.norm(old), np.linalg.norm(new)
                if min(l0, l1) < 1e-6:
                    continue
                q = qarc(old, new)
                if h == i:
                    self.Q[h] = qmul(q, self.Q[h])
                for v in vols:
                    if v in ids and branch:
                        # ya se ha movido con la rama: solo se reorienta
                        self.C[v] -= delta
                    d = self.C[v] - base
                    along = float(d @ old) / l0
                    side = d - old / l0 * along
                    self.C[v] = (self.C[self.P[h]] + new / l1 * along * l1 / l0
                                 + qmat(q) @ side)
                    self.Q[v] = qmul(q, self.Q[v])
                    if v not in ids:
                        ids = ids + [v]
        if sym:
            self._mirror_edit(ids)

    def scale(self, i, f, sym, branch=False):
        ids = self.branch(i) if branch else [i]
        if branch:
            piv = self.C[self.P[i]] if self.P[i] >= 0 else self.C[i]
            self.C[ids] = piv + (self.C[ids] - piv) * f
        self.R[ids] = np.maximum(self.R[ids] * f, 1e-4)
        if sym:
            self._mirror_edit(ids)

    def set_shape(self, i, shape, sym):
        if np.ptp(self.S[i]) < 1e-4 and not self.V[i]:    # era redonda: se orienta con su tramo
            self.Q[i] = self.frame(i)
        self.S[i] = np.clip(shape, 0.1, 5)
        if sym:
            self._mirror_edit([i])

    def twist(self, i, angle, sym, to=None):
        """Gira la rama de i sobre la recta que va de su padre a la esfera `to`, que no
        se mueve. Sin `to`, sobre su propio tramo."""
        if self.P[i] < 0:
            return False
        axis = self.C[i if to is None else to] - self.C[self.P[i]]
        if np.linalg.norm(axis) < 1e-9:
            return False
        return self.rotate(i, axis, angle, sym)

    def rotate(self, i, axis, angle, sym):
        """Gira la rama de i alrededor de su padre. False si la simetría lo impide."""
        if self.P[i] < 0:
            return False
        axis = np.array(axis, float)
        axis /= np.linalg.norm(axis)
        if sym and self.is_central(i):
            if abs(axis[0]) < 0.3:
                return False
            axis = np.array([np.sign(axis[0]), 0.0, 0.0])
        ids = self.branch(i)
        # un volumen gira sobre sí mismo; una esfera, desde su articulación
        piv = self.C[i if self.V[i] else self.P[i]].copy()
        q = qaxis(axis, angle)
        self.C[ids] = piv + (self.C[ids] - piv) @ qmat(q).T
        self.Q[ids] = qmul(q, self.Q[ids])
        if sym:
            self._mirror_edit(ids)
        return True

    # -- consulta --------------------------------------------------------
    def segments(self):
        return [(int(p), i) for i, p in enumerate(self.P) if p >= 0 and not self.V[i]]

    def bounds(self, ids=None):
        ids = list(range(len(self))) if ids is None else ids
        ids = [i for i in ids if self.V[i] >= 0]
        ext = np.linalg.norm(self.shapes()[ids], axis=2)
        return (self.C[ids] - ext).min(0), (self.C[ids] + ext).max(0)

    def is_symmetric(self):
        if not len(self) or (self.M < 0).any():
            return False
        e = 1e-5
        E = self.shapes()
        return bool(np.abs(self.C[self.M] * FLIP - self.C).max() < e
                    and (self.V[self.M] == self.V).all()
                    and np.abs(E[self.M] * np.outer(FLIP, FLIP) - E).max() < e)

    def pick(self, o, d, solid=False):
        """Rayo (o, d) → ('NODE'|'LINK', índice, t) o None. LINK usa el hijo.
        `solid`: los tramos son esferas enlazadas, con su grosor completo."""
        o, d = np.asarray(o, float), np.asarray(d, float)
        d = d / np.linalg.norm(d)
        best = None
        E = self.shapes()

        def hit(C, E):
            W = np.linalg.inv(E)
            v, e = np.einsum('nij,nj->ni', W, o - C), W @ d
            a = (e * e).sum(1)
            b = (v * e).sum(1)
            disc = b * b - a * ((v * v).sum(1) - 1)
            t = np.where(disc >= 0, (-b - np.sqrt(np.maximum(disc, 0))) / a, np.inf)
            k = int(np.argmin(t))
            return k, t[k]

        if len(self):
            k, t = hit(self.C, E)
            if np.isfinite(t):
                best = ('NODE', k, t)
        if solid:
            links = [(p, i, E[p], E[i]) for p, i in self.segments()]
        else:
            ln = Links.build(self, E)
            links = [(p, i, Ea, Eb) for (p, i), Ea, Eb in zip(ln.segs, ln.Ea, ln.Eb)]
        for p, i, Ea, Eb in links:
            if p == i:
                continue
            u = np.linspace(0, 1, 18)[1:-1, None]
            k, t = hit(self.C[p] * (1 - u) + self.C[i] * u,
                       (Ea * (1 - u[..., None]) + Eb * u[..., None]) * (.97 if solid else .88))
            if np.isfinite(t) and (best is None or t < best[2]):
                best = ('LINK', i, t)
        return best
