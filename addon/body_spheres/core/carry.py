# SPDX-License-Identifier: MIT
"""Dónde estaba cada punto de la piel antes de editar las esferas."""
import numpy as np

from .rotation import qarc, qconj, qmat, qmul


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
        self.segs = new.segments() + [(i, i) for i in range(n) if new.P[i] < 0 or new.V[i] > 0]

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

    def __call__(self, P):
        """Posición anterior de cada punto, giro y escala de ida, y grosor local."""
        n = len(P)
        best, T, S = np.full(n, np.inf), np.zeros(n), np.zeros(n, int)
        for k, (p, i) in enumerate(self.segs):
            ba = self.C[i] - self.C[p]
            v = P - self.C[p]
            t = np.clip(v @ ba / max(ba @ ba, 1e-18), 0, 1)
            d = np.linalg.norm(v - t[:, None] * ba, axis=1) - (self.R[p] + (self.R[i] - self.R[p]) * t)
            m = d < best
            best[m], T[m], S[m] = d[m], t[m], k
        p, i = np.array(self.segs, int).reshape(-1, 2)[S].T
        u = T[:, None]
        size = self.R[p] + (self.R[i] - self.R[p]) * T
        # el giro de un tramo entra a lo largo de la articulación, no de golpe
        L = np.linalg.norm(self.C[i] - self.C[p], axis=1)
        q = _nlerp(self.turn[p], self.turn[i], np.where(p == i, 1, np.clip(
            T * L / np.maximum(self.R[p], 1e-9), 0, 1)))
        M, s = qmat(q), self.scale[p] + (self.scale[i] - self.scale[p]) * T
        off = P - (self.C[p] * (1 - u) + self.C[i] * u)
        at = self.at[p] * (1 - u) + self.at[i] * u + np.einsum('nij,nj->ni', M, off) * s[:, None]
        return at, M, s, size


def undo(M, s, D):
    """Devuelve a la figura nueva un desplazamiento medido en la anterior."""
    return np.einsum('nji,nj->ni', M, D) / s[:, None]
