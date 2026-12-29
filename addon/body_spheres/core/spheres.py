# SPDX-License-Identifier: GPL-3.0-or-later
"""Vista de esferas y tramos, sin fusionar."""
import numpy as np

from .links import Links


def _cube_sphere(n=6):
    g = np.tan(np.linspace(-1, 1, n + 1) * np.pi / 4)
    V, F = [], []
    for ax in range(3):
        for s in (-1, 1):
            base = len(V) * (n + 1) ** 2
            a, b = np.meshgrid(g, g, indexing='ij')
            p = np.empty((n + 1, n + 1, 3))
            p[..., ax], p[..., (ax + 1) % 3], p[..., (ax + 2) % 3] = s, a, b
            V.append(p.reshape(-1, 3))
            i, j = np.meshgrid(np.arange(n), np.arange(n), indexing='ij')
            q = (i * (n + 1) + j).ravel() + base
            f = np.stack([q, q + n + 1, q + n + 2, q + 1], 1)
            F.append(f if s > 0 else f[:, ::-1])
    # Suelda los bordes compartidos entre las seis caras del cubo
    V, inv = np.unique(np.round(np.concatenate(V), 6), axis=0, return_inverse=True)
    F = inv.reshape(-1)[np.concatenate(F)]
    return V / np.linalg.norm(V, axis=1)[:, None], F


SPHERE_VERTS, SPHERE_FACES = _cube_sphere()


def warp_segment(a, b, E1, E2):
    """Espacio en el que el tramo se parece a un cono redondo."""
    W = np.linalg.inv((E1 + E2) / 2)
    ba = W @ (b - a)
    L = float(np.linalg.norm(ba))
    k = np.cbrt(np.linalg.det(W))
    return W, ba, L, np.cbrt(np.linalg.det(E1)) * k, np.cbrt(np.linalg.det(E2)) * k


def spheres_mesh(tree, sides=16):
    """Malla de edición. Devuelve vértices, quads e índice de material."""
    n = len(tree)
    E = tree.shapes()
    V = [(np.einsum('vj,nij->nvi', SPHERE_VERTS, E) + tree.C[:, None]).reshape(-1, 3)]
    F = [(SPHERE_FACES[None] + (np.arange(n) * len(SPHERE_VERTS))[:, None, None]).reshape(-1, 4)]
    kind = np.where(tree.V == 2, 5, np.where(tree.V > 0, 3, np.where(tree.V < 0, 4, 0)))
    mats = [np.repeat(kind, len(SPHERE_FACES))]
    off = n * len(SPHERE_VERTS)
    ang = np.arange(sides) * 2 * np.pi / sides
    k = np.arange(sides)
    quad = np.stack([k, (k + 1) % sides, (k + 1) % sides + sides, k + sides], 1)
    ln = Links.build(tree, E)
    for (p, i), Ea, Eb in zip(ln.segs, ln.Ea, ln.Eb):
        if p == i:
            continue
        _, ax, L, r1, r2 = warp_segment(tree.C[p], tree.C[i], Ea, Eb)
        if L <= abs(r1 - r2) + 1e-6:
            continue
        ax = ax / L
        sa = (r1 - r2) / L
        ca = np.sqrt(1 - sa * sa)
        u = np.cross(ax, np.eye(3)[np.argmin(np.abs(ax))])
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        nrm = ax * sa + (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w) * ca * 0.88
        for q, e in ((p, Ea), (i, Eb)):
            V.append(tree.C[q] + nrm @ e.T)
        F.append(quad + off)
        mats.append(np.ones(sides, int))
        off += 2 * sides
    return np.concatenate(V), np.concatenate(F), np.concatenate(mats)


KEY, LINK_A, LINK_B = 14, 15, 16        # colores: esfera y enlaces alternos
LINK_STEP, LINK_SIZE = .42, .97         # separación y tamaño de los enlaces


def link_spheres(tree):
    """Enlaces entre cada esfera y su padre: esferas que pasan de un tamaño al otro.
    Devuelve centros, matrices y tono (0 o 1) de cada una."""
    E = tree.shapes()
    R = np.cbrt(np.linalg.det(E))
    C, M, tone = [], [], []
    for p, i in tree.segments():
        a, b = tree.C[p], tree.C[i]
        L = float(np.linalg.norm(b - a))
        if L < 1e-9:
            continue
        # solo se crean los que asoman entre las dos esferas
        s, n = .8 * R[p] / L, 0
        end = 1 - .3 * R[i] / L
        while s < end and n < 200:
            C.append(a + (b - a) * s)
            M.append((E[p] * (1 - s) + E[i] * s) * LINK_SIZE)
            tone.append(n // 2 % 2)
            s += LINK_STEP * (R[p] * (1 - s) + R[i] * s) / L
            n += 1
    return np.array(C).reshape(-1, 3), np.array(M).reshape(-1, 3, 3), np.array(tone, int)


def chain_mesh(tree):
    """Malla de edición hecha solo con esferas: las del árbol y sus enlaces."""
    C, M, tone = link_spheres(tree)
    C = np.concatenate([tree.C, C])
    M = np.concatenate([tree.shapes(), M])
    n = len(C)
    V = np.einsum('vj,nij->nvi', SPHERE_VERTS, M) + C[:, None]
    F = SPHERE_FACES[None] + (np.arange(n) * len(SPHERE_VERTS))[:, None, None]
    kind = np.where(tree.V == 2, 5, np.where(tree.V > 0, 3, np.where(tree.V < 0, 4, KEY)))
    kind = np.concatenate([kind, np.where(tone > 0, LINK_B, LINK_A)])
    return V.reshape(-1, 3), F.reshape(-1, 4), np.repeat(kind, len(SPHERE_FACES))
