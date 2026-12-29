# SPDX-License-Identifier: MIT
"""Revisión de la estructura: lo que dará una malla apretada o plegada."""
import numpy as np

ADVICE = {      # clave: (qué pasa, cómo se arregla)
    'HIDDEN': ("Queda dentro de su padre", "Sácala o bórrala: no aporta forma"),
    'TWINS': ("Dos ramas nacen casi en el mismo sitio", "Sepáralas o ramifica desde otra esfera"),
    'FORKS': ("Dos ramificaciones demasiado juntas", "Aléjalas: sus caras no caben entre ambas"),
    'CROWD': ("Demasiadas ramas en una esfera", "Reparte algunas en una esfera vecina"),
    'SHARP': ("Codo muy cerrado y sin apoyos", "Usa «Reforzar articulación»"),
    'CROSS': ("Atraviesa otra rama sin estar unida", "Sepáralas o cambia la pose"),
}


def review(t):
    """[(esfera, clave)] de más a menos grave. En figuras simétricas, un solo lado."""
    out = []
    n = len(t)
    solid = [i for i in range(n) if not t.V[i]]
    kids = {i: t.links_from(i) for i in solid}
    R = np.cbrt(np.linalg.det(t.shapes())) if n else np.zeros(0)
    gap = lambda a, b: float(np.linalg.norm(t.C[a] - t.C[b]))
    for i in solid:
        p = int(t.P[i])
        if p >= 0 and not kids[i] and gap(i, p) + R[i] < R[p]:
            out.append((i, 'HIDDEN'))
        for k, a in enumerate(kids[i]):
            for b in kids[i][k + 1:]:
                if gap(a, b) < .4 * (R[a] + R[b]):
                    out.append((b, 'TWINS'))
        if len(kids[i]) > 1 and p >= 0 and len(kids[p]) > 1 and gap(i, p) < .6 * (R[i] + R[p]):
            out.append((i, 'FORKS'))
        if len(kids[i]) > 12:
            out.append((i, 'CROWD'))
        if p >= 0 and len(kids[i]) == 1:
            a, b = t.direction(i), t.C[kids[i][0]] - t.C[i]
            la, lb = np.linalg.norm(a), np.linalg.norm(b)
            if min(la, lb) > 2.2 * R[i] and a @ b < .2 * la * lb:
                out.append((i, 'SHARP'))
    out += [(i, 'CROSS') for i in _crossings(t, solid, R)]
    order = list(ADVICE)
    seen, clean = set(), []
    for i, key in sorted(out, key=lambda x: (order.index(x[1]), x[0])):
        j = t.pair(i)
        if (i, key) not in seen and (j, key) not in seen:
            seen.add((i, key))
            clean.append((i, key))
    return clean


def _crossings(t, solid, R):
    """Esferas que se meten en otra con la que no tienen parentesco cercano."""
    ids = np.array(solid, int)
    if len(ids) < 2:
        return []
    D = np.linalg.norm(t.C[ids][:, None] - t.C[ids][None], axis=2)
    near = np.argwhere(np.triu(D < .5 * (R[ids][:, None] + R[ids][None]), 1))
    out = []
    for a, b in near:
        a, b = int(ids[a]), int(ids[b])
        if _apart(t, a, b, R):
            out.append(b)
    return out


def _apart(t, a, b, R):
    """¿Hay entre ellas, siguiendo el árbol, bastante más camino que grosor?"""
    def way(i):
        path, s = {i: 0.0}, 0.0
        while t.P[i] >= 0:
            s += float(np.linalg.norm(t.direction(i)))
            i = int(t.P[i])
            path[i] = s
        return path
    x, y = way(a), way(b)
    meet = min((x[k] + y[k] for k in x if k in y), default=np.inf)
    return meet > 3 * (R[a] + R[b])
