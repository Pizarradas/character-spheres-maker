# SPDX-License-Identifier: MIT
"""Dónde estaba cada punto de la piel antes de editar las esferas."""
import numpy as np

from .rotation import qarc, qconj, qmat, qmul

BEND = .5      # largo mínimo, en radios, en el que una articulación reparte su giro


def match(new, old):
    """Para cada esfera de `new`, la misma en `old`, o -1 si no existía."""
    where = {int(u): k for k, u in enumerate(old.U) if u > 0}
    return np.array([where.get(int(u), -1) for u in new.U], int)


def _nlerp(a, b, w):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b)
    q = a + (b - a) * w[:, None]
    return q / np.maximum(np.linalg.norm(q, axis=1), 1e-9)[:, None]


class Carry:
    """Lleva puntos de la figura `new` a su sitio en `old`.

    Cada punto se mide desde el tramo que tiene más cerca: a qué altura cae, hacia qué
    lado y a qué distancia. Con eso se vuelve a colocar en el mismo tramo de la otra
    figura, aunque haya cambiado de postura, de largo o de grosor."""

    def __init__(self, new, old):
        self.C = new.C
        self.R = np.cbrt(np.linalg.det(new.shapes()))
        self.same = match(new, old)
        self.ok = bool((self.same >= 0).any())
        if not self.ok:
            return
        n = len(new)
        size = np.cbrt(np.linalg.det(old.shapes()))
        self.at, self.scale = np.zeros((n, 3)), np.ones(n)
        self.turn = np.tile([1.0, 0, 0, 0], (n, 1))
        for i in np.flatnonzero(self.same >= 0):
            k = self.same[i]
            self.at[i], self.scale[i] = old.C[k], size[k] / self.R[i]
            self.turn[i] = qmul(old.Q[k], qconj(new.Q[i]))
        self.turn /= np.linalg.norm(self.turn, axis=1)[:, None]
        for i in new.order():           # esferas nuevas: los padres van antes
            if self.same[i] < 0:
                self._place(new, i)
        for i in new.order():           # el giro lleva cada tramo justo sobre el suyo
            p = int(new.P[i])
            if p < 0 or new.V[i]:
                continue
            a, b = new.C[i] - new.C[p], self.at[i] - self.at[p]
            if min(np.linalg.norm(a), np.linalg.norm(b)) > 1e-9:
                self.turn[i] = qmul(qarc(qmat(self.turn[i]) @ a, b), self.turn[i])
        self._joints(new)
        self.segs = new.segments() + [(i, i) for i in range(n) if new.P[i] < 0 or new.V[i] > 0]

    def _joints(self, t):
        """Articulaciones de una sola rama: la esfera que sigue, hacia dónde cruzan y la
        mitad de lo que ocupa el giro. Al doblar, la piel de fuera se abre en abanico."""
        n = len(t)
        self.next, self.axis, self.half = np.full(n, -1), np.zeros((n, 3)), np.ones(n)
        for j in range(n):
            p, kids = int(t.P[j]), t.links_from(j)
            if p < 0 or t.V[j] or len(kids) != 1:
                continue
            a, b = t.C[j] - t.C[p], t.C[kids[0]] - t.C[j]
            la, lb = np.linalg.norm(a), np.linalg.norm(b)
            if min(la, lb) < 1e-9:
                continue
            a, b = a / la, b / lb
            both = float(np.linalg.norm(a + b))
            if both > 1e-3:         # del todo plegada no hay un lado de fuera
                self.next[j], self.axis[j] = kids[0], (a + b) / both
                self.half[j] = self.R[j] * max(np.linalg.norm(a - b) / 2, BEND)

    def _place(self, t, i):
        """Una esfera insertada cae entre sus vecinas; una rama nueva, junto a su padre."""
        p = int(t.P[i])
        if p < 0:
            k = int(np.flatnonzero(self.same >= 0)[0])
            self.turn[i], self.scale[i] = self.turn[k], self.scale[k]
            self.at[i] = self.at[k] + qmat(self.turn[k]) @ (t.C[i] - t.C[k]) * self.scale[k]
            return
        gap, k = float(np.linalg.norm(t.C[i] - t.C[p])), i
        far, kids = 0.0, t.links_from(i)
        while kids and self.same[k] < 0:
            far += float(np.linalg.norm(t.C[kids[0]] - t.C[k]))
            k = kids[0]
            kids = t.links_from(k)
        if self.same[k] >= 0 and not t.V[i]:
            f = gap / max(gap + far, 1e-9)
            self.at[i] = self.at[p] + (self.at[k] - self.at[p]) * f
            self.scale[i] = self.scale[p] + (self.scale[k] - self.scale[p]) * f
            self.turn[i] = self.turn[k]
        else:
            self.turn[i], self.scale[i] = self.turn[p], self.scale[p]
            self.at[i] = self.at[p] + qmat(self.turn[p]) @ (t.C[i] - t.C[p]) * self.scale[p]

    def __call__(self, P, N=None):
        """Posición anterior de cada punto, giro y escala de ida, y grosor local. Con las
        normales `N`, un punto no se mide desde un tramo ajeno que solo lo toca, como
        el muslo y la pantorrilla de una rodilla muy doblada."""
        n = len(P)
        best, T, S = np.full(n, np.inf), np.zeros(n), np.zeros(n, int)
        for k, (p, i) in enumerate(self.segs):
            ba = self.C[i] - self.C[p]
            v = P - self.C[p]
            t = np.clip(v @ ba / max(ba @ ba, 1e-18), 0, 1)
            v, r = v - t[:, None] * ba, self.R[p] + (self.R[i] - self.R[p]) * t
            d = np.linalg.norm(v, axis=1) - r
            if N is not None:
                d += np.where(np.einsum('ij,ij->i', v, N) < 0, r, 0)
            m = d < best
            best[m], T[m], S[m] = d[m], t[m], k
        p, i = np.array(self.segs, int).reshape(-1, 2)[S].T
        u = T[:, None]
        size = self.R[p] + (self.R[i] - self.R[p]) * T
        # el giro de un tramo entra a lo largo de la articulación, no de golpe
        L = np.linalg.norm(self.C[i] - self.C[p], axis=1)
        q = _nlerp(self.turn[p], self.turn[i], np.where(p == i, 1, np.clip(
            T * L / np.maximum(self.R[p], 1e-9), 0, 1)))
        # y en una articulación doblada se reparte por todo el abanico de fuera
        j = np.where(T < .5, p, i)
        m = np.flatnonzero((p != i) & (self.next[j] >= 0))
        j = j[m]
        w = np.einsum('ij,ij->i', P[m] - self.C[j], self.axis[j]) / self.half[j]
        q[m] = _nlerp(self.turn[j], self.turn[self.next[j]], np.clip(.5 + w / 2, 0, 1))
        M, s = qmat(q), self.scale[p] + (self.scale[i] - self.scale[p]) * T
        off = P - (self.C[p] * (1 - u) + self.C[i] * u)
        at = self.at[p] * (1 - u) + self.at[i] * u + np.einsum('nij,nj->ni', M, off) * s[:, None]
        return at, M, s, size


def undo(M, s, D):
    """Devuelve a la figura nueva un desplazamiento medido en la anterior."""
    return np.einsum('nji,nj->ni', M, D) / s[:, None]
