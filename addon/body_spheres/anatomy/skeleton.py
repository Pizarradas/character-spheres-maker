# SPDX-License-Identifier: MIT
"""Recorridos de cada parte y articulaciones."""
import numpy as np


def part_runs(t, tag):
    """Recorridos de una parte del cuerpo: [padre, esfera, esfera...]."""
    out = []
    for i in range(len(t)):
        if t.T[i] != tag or t.V[i]:
            continue
        p = int(t.P[i])
        if p >= 0 and t.T[p] == tag:
            continue
        run = [p, i] if p >= 0 else [i]
        while True:
            nxt = [c for c in t.links_from(run[-1]) if t.T[c] == tag]
            if t.is_central(run[-1]):       # la columna no se desvía a un lado
                nxt = [c for c in nxt if t.is_central(c)]
            if not nxt:
                break
            run.append(max(nxt, key=lambda c: (t.is_central(c), round(t.R[c], 6), -c)))
        if len(run) > 1:
            out.append(run)
    return out


def joints(t):
    """Esferas que son articulación. Las demás solo dan forma: al posar, su
    tramo gira desde la articulación anterior."""
    n = len(t)
    links = [t.links_from(i) for i in range(n)]
    out = np.array([bool(links[i]) and not t.V[i] for i in range(n)], bool)
    if 'arm' not in t.T or len(part_runs(t, 'leg')) != 2:
        return out              # animales y formas libres: todas articulan
    same = [[c for c in links[i] if t.T[c] == t.T[i]] for i in range(n)]

    def off(tag):
        ids = [i for i in range(n) if t.T[i] == tag and not t.V[i]]
        out[ids] = False
        return ids

    def last(ids):
        for i in ids:
            out[i] = not same[i]
    for tag in ('arm', 'leg'):
        last(off(tag))
        for run in part_runs(t, tag):
            f = mid_joint(t, run)
            L = np.cumsum([0] + [np.linalg.norm(t.direction(i)) for i in run[1:]])
            k = int(np.argmin(np.abs(L / L[-1] - f)))
            if 0 < k < len(run) - 1:
                out[run[k]] = True
    for tag in ('shoulder', 'hip', 'neck'):
        last(off(tag))
    off('head')
    trunk = off('torso')
    spine = [i for i in trunk if t.is_central(i) or t.P[i] < 0]
    last(trunk)
    for i in trunk:
        if t.P[i] < 0:
            out[i] = True
    inner = [i for i in spine if t.P[i] >= 0 and same[i]]
    if inner:                   # la cintura: el punto más estrecho del tronco
        out[min(inner, key=lambda i: t.R[i] * t.S[i][0])] = True
    for i in off('hand'):
        if t.T[t.P[i]] != 'hand':       # palma: sus dedos nacen de ella
            chains = {c: len(t.branch(c)) for c in same[i]}
            top = max(chains.values(), default=0)
            for c, size in chains.items():
                # en las manos completas la primera esfera es hueso de la palma
                bone = top >= 5 and size == top
                for k in t.branch(c):
                    out[k] = bool(links[k]) and not (bone and k == c)
    for i in off('foot'):
        p = int(t.P[i])
        if t.T[p] != 'foot':
            out[i] = bool(same[i]) and t.R[i] <= t.R[p] and not out[p]
            if t.R[i] <= t.R[p]:
                out[i], out[p] = bool(same[i]), False
        else:                   # los dedos doblan desde la bola del pie
            out[i] = bool(same[i]) and (len(same[i]) > 1 or (out[p] and t.T[t.P[p]] == 'foot'))
    return out


def handle(t, i, pivots=None):
    """Esfera que hay que girar al tirar de i para doblar por una articulación."""
    if t.V[i]:
        return i
    pivots = joints(t) if pivots is None else pivots
    while t.P[i] >= 0:
        p = int(t.P[i])
        if pivots[p] or t.T[p] != t.T[i]:
            break
        i = p
    return i


def point_along(t, run, f):
    """Punto, esfera que lo lleva y semiejes de la figura en la fracción f."""
    L = [np.linalg.norm(t.C[b] - t.C[a]) for a, b in zip(run, run[1:])]
    s = f * sum(L)
    for k, l in enumerate(L):
        if s <= l or k == len(L) - 1:
            break
        s -= l
    a, b = run[k], run[k + 1]
    u = min(s / max(L[k], 1e-9), 1)
    ra, rb = t.R[a] * t.S[a], t.R[b] * t.S[b]
    if t.T[a] != t.T[b]:        # nace en otra parte: manda su propio grosor
        ra = np.minimum(ra, rb * 1.15)
    host = a if f <= 0 and t.T[a] == t.T[b] else b
    return t.C[a] * (1 - u) + t.C[b] * u, host, ra * (1 - u) + rb * u


def mid_joint(t, run):
    """Fracción donde está el codo o la rodilla: el punto más estrecho del
    tercio central."""
    L = np.cumsum([0] + [np.linalg.norm(t.direction(i)) for i in run[1:]])
    f = L / L[-1]
    mid = [k for k in range(1, len(run)) if .35 < f[k] < .72]
    return f[min(mid, key=lambda k: t.R[run[k]])] if mid else .5
