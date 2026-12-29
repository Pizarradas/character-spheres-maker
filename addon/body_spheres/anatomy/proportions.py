# SPDX-License-Identifier: GPL-3.0-or-later
"""Tipos de cuerpo y proporciones."""
import numpy as np

PROPS = (       # clave, nombre, descripción
    ('head', "Cabeza", "Tamaño de la cabeza"),
    ('neck', "Cuello", "Largo del cuello"),
    ('shoulders', "Hombros", "Ancho de hombros"),
    ('torso', "Torso", "Largo del torso"),
    ('hips', "Cadera", "Ancho de cadera"),
    ('arms', "Brazos", "Largo de los brazos"),
    ('hands', "Manos", "Tamaño de las manos"),
    ('legs', "Piernas", "Largo de las piernas"),
    ('feet', "Pies", "Tamaño de los pies"),
    ('trunk', "Grosor del tronco", "Volumen de torso y cadera"),
    ('limbs', "Grosor de extremidades", "Volumen de brazos y piernas"),
)


TYPES = {
    'NATURAL': ("Natural", "Proporción realista de 7,5 cabezas", {}),
    'HEROIC': ("Heroico", "Hombros anchos y cabeza pequeña",
               dict(head=.93, neck=.95, shoulders=1.28, torso=1.04, hips=.98, arms=1.05,
                    hands=1.1, legs=1.06, feet=1.08, trunk=1.10, limbs=1.22)),
    'SLIM': ("Estilizado", "Alto y fino, tipo ilustración de moda",
             dict(head=.92, neck=1.25, shoulders=.95, torso=.95, hips=.95, arms=1.08,
                  hands=.95, legs=1.25, feet=.95, trunk=.86, limbs=.80)),
    'HEAVY': ("Corpulento", "Tronco voluminoso y extremidades gruesas",
              dict(head=1.0, neck=.7, shoulders=1.22, torso=1.0, hips=1.2, arms=.97,
                   hands=1.08, legs=.92, feet=1.08, trunk=1.45, limbs=1.35)),
    'TOON': ("Cartoon", "Cabeza grande, manos y pies marcados",
             dict(head=1.9, neck=.7, shoulders=.92, torso=.85, hips=.95, arms=.92,
                  hands=1.5, legs=.80, feet=1.45, trunk=.95, limbs=.95)),
    'CHILD': ("Infantil", "Unas 5 cabezas, formas cortas y suaves",
              dict(head=1.45, neck=.7, shoulders=.86, torso=.88, hips=.95, arms=.80,
                   hands=1.0, legs=.74, feet=1.05, trunk=1.0, limbs=1.05)),
    'CHIBI': ("Chibi", "Unas 3 cabezas, muy sintético",
              dict(head=2.7, neck=.4, shoulders=.85, torso=.75, hips=1.0, arms=.62,
                   hands=1.25, legs=.50, feet=1.3, trunk=1.1, limbs=1.2)),
}


def apply_proportion(t, key, f):
    """Multiplica una proporción por f partiendo de la figura tal como está,
    así que respeta lo que se haya cambiado a mano. Los pies no se mueven del
    suelo."""
    if not len(t):
        return
    tag = np.array(t.T, dtype=object)
    vol = t.V != 0
    order = t.order()
    off = np.array([t.C[i] - t.C[t.P[i]] if t.P[i] >= 0 else t.C[i]
                    for i in range(len(t))])
    floor = t.bounds()[0][2]
    child = t.P >= 0

    def sel(*names):
        return child & ~vol & np.isin(tag, names)

    def volumes(names, along=1.0, side=1.0, size=1.0):
        """Los volúmenes cambian con el tramo que los lleva."""
        for v in np.flatnonzero(vol & np.isin(tag, names)):
            u = t.direction(int(t.P[v]))
            u = u / max(np.linalg.norm(u), 1e-9)
            a = (off[v] @ u) * u
            off[v] = a * along + (off[v] - a) * side
            t.R[v] *= size

    def whole(*names):
        volumes(names, f, f, f)
        m = sel(*names)
        off[m] *= f
        t.R[m] *= f
    if key == 'head':
        whole('head', 'ear', 'horn')
        t.R[sel('neck')] *= f ** 0.45
    elif key == 'neck':
        volumes(('neck',), along=f)
        off[sel('neck')] *= f
    elif key == 'shoulders':
        off[sel('shoulder'), 0] *= f
    elif key == 'torso':
        volumes(('torso',), along=f)
        off[sel('torso')] *= f
    elif key == 'hips':
        off[sel('hip'), 0] *= f
        m = (tag == 'torso') & (t.P < 0)
        t.S[m, 0] *= f ** 0.6
    elif key == 'arms':
        volumes(('arm', 'wing', 'fin'), along=f)
        off[sel('arm', 'wing', 'fin')] *= f
    elif key == 'legs':
        volumes(('leg',), along=f)
        off[sel('leg')] *= f
        m = np.array([tag[i] == 'foot' and t.P[i] >= 0 and tag[t.P[i]] == 'leg'
                      for i in range(len(t))])
        off[m] *= f
    elif key == 'hands':
        whole('hand')
    elif key == 'feet':
        volumes(('foot',), f, f, f)
        m = sel('foot')
        first = np.array([m[i] and tag[t.P[i]] != 'foot' for i in range(len(t))])
        off[m & ~first] *= f
        t.R[m] *= f
    elif key == 'trunk':
        volumes(('torso', 'hip'), side=f, size=f)
        t.R[~vol & np.isin(tag, ('torso', 'hip'))] *= f
        t.R[sel('neck', 'shoulder')] *= f ** 0.5
    elif key == 'limbs':
        volumes(('arm', 'leg'), side=f, size=f)
        t.R[sel('arm', 'leg')] *= f
        t.R[sel('shoulder', 'hip')] *= f ** 0.5
    for i in order:
        t.C[i] = off[i] + (t.C[t.P[i]] if t.P[i] >= 0 else 0)
    t.C[:, 2] += floor - t.bounds()[0][2]


def scale_all(t, f):
    t.C *= f
    t.R *= f


def heads_tall(t):
    ids = [i for i in range(len(t)) if t.T[i] == 'head']
    if not ids:
        return 0
    a, b = t.bounds(ids)
    lo, hi = t.bounds()
    return (hi[2] - lo[2]) / max(b[2] - a[2], 1e-9)


def head_height(t):
    ids = [i for i in range(len(t)) if t.T[i] == 'head' and not t.V[i]]
    if not ids:
        return 0
    lo, hi = t.bounds(ids)
    return hi[2] - lo[2]
