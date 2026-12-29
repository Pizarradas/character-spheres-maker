# SPDX-License-Identifier: GPL-3.0-or-later
"""Maniquíes de perfiles marcados."""
import numpy as np

from ..anatomy.labels import FRONT
from ..core.tree import Tree
from .extremities import foot_figure, hand_figure

# Perfiles por secciones: (x, y, z, semieje x, semieje y, semieje z[, corte, arco])
# con la altura total = 1. Solo hay junta donde se marca CUT.
CUT, WHOLE, JOINED = 1, -1, -2


FIGURES = {
    'HEROINE': dict(
        name="Heroína", about="Reloj de arena, caderas y muslos marcados, de puntillas",
        curve=1.0,
        torso=((0, .012, .543, .078, .058, .048), (0, .008, .592, .0665, .049, .030), (0, .004, .632, .050, .040, .024, CUT, -.35),
               (0, .000, .660, .0465, .037, .024), (0, -.002, .690, .052, .042, .024, CUT, .10),
               (0, -.013, .738, .066, .056, .036), (0, -.004, .772, .070, .049, .026, CUT, .50),
               (0, .006, .800, .060, .036, .022), (0, .012, .828, .031, .026, .016)),
        neck=((0, .010, .855, .0190, .0205, .016), (0, .006, .902, .0180, .0195, .016)),
        head=((0, .000, .944, .0470, .059, .056, CUT, 0), (0, -.020, .896, .0325, .036, .029)),
        shoulder=((.076, .008, .800, .026, .026, .024), (.098, .009, .781, .030, .031, .030)),
        arm=((.112, .010, .738, .0235, .0255, .024, CUT, 0), (.120, .011, .704, .0200, .0225, .022),
             (.131, .013, .664, .0160, .0170, .015, CUT, 0), (.137, .006, .632, .0240, .0250, .026),
             (.143, -.004, .578, .0155, .0165, .018), (.148, -.012, .522, .0098, .0118, .010, CUT, 0)),
        hip=((.0455, .012, .519, .0520, .059, .050),),
        leg=((.0535, .006, .455, .0515, .056, .046), (.049, -.004, .394, .0400, .0430, .040),
             (.038, -.005, .326, .0265, .0275, .022, CUT, 0), (.044, .012, .264, .0325, .0350, .032),
             (.037, .012, .180, .0185, .0205, .026), (.032, .008, .101, .0108, .0125, .012, CUT, 0)),
        hand=.0215, fingers=(1.0, .92), foot=(.88, .62), bits=(("Glúteo", 'hip', .041, .044, .528, .047, (1, .95, 1.02), 1),)),
    'HERO': dict(
        name="Héroe", about="Espalda en V, gemelos y antebrazos en rombo", curve=.35,
        torso=((0, .010, .533, .074, .056, .044), (0, .006, .574, .0695, .052, .026), (0, .004, .606, .066, .049, .022, CUT, -.10),
               (0, .001, .646, .0645, .047, .026), (0, .000, .688, .0690, .049, .022, CUT, .10),
               (0, -.010, .728, .0920, .063, .032), (0, -.006, .762, .1070, .062, .024, CUT, .50),
               (0, .006, .796, .1020, .047, .024), (0, .012, .834, .0480, .034, .018)),
        neck=((0, .012, .858, .0290, .0290, .016), (0, .008, .905, .0260, .0270, .016)),
        head=((0, .000, .944, .0490, .061, .056, CUT, 0), (0, -.022, .895, .0375, .038, .030)),
        shoulder=((.106, .006, .796, .036, .036, .034), (.130, .007, .772, .038, .041, .038)),
        arm=((.146, .009, .724, .0330, .0350, .028, CUT, 0), (.151, .009, .692, .0310, .0350, .026),
             (.159, .013, .640, .0195, .0210, .014, CUT, 0), (.164, .006, .602, .0335, .0310, .018),
             (.166, -.004, .548, .0190, .0205, .020), (.168, -.012, .488, .0118, .0145, .010, CUT, 0)),
        hip=((.043, .010, .513, .0475, .056, .046),),
        leg=((.0525, .004, .448, .0495, .055, .044), (.051, -.004, .370, .0385, .0430, .040),
             (.048, -.006, .290, .0250, .0275, .020, CUT, 0), (.051, .010, .222, .0375, .0380, .018),
             (.049, .012, .140, .0205, .0220, .028), (.048, .010, .060, .0110, .0135, .010, CUT, 0)),
        hand=.0270, fingers=(.9, 1.08), foot=(1.0, 0), bits=(("Glúteo", 'hip', .038, .040, .520, .042, (1, .92, 1.0), 1),
                          ("Trapecio", 'torso', .046, .014, .818, .026, (1.7, .85, .8), 1))),
}


def mannequin(kind='HEROINE', exaggeration=1.0, head=1.0, spec=None):
    spec = spec or FIGURES[kind]
    structure = 'muscles' in spec
    t = Tree()
    sizes = [np.cbrt(np.prod(r[3:6])) for k in ('arm', 'leg') for r in spec[k]]
    mean = float(np.exp(np.mean(np.log(sizes))))

    def put(p, row, tag, scale=1.0):
        ax = np.array(row[3:6]) * scale
        r = float(np.cbrt(ax.prod()))
        if tag in ('arm', 'leg'):
            r2 = mean * (r / mean) ** exaggeration
            ax, r = ax * r2 / r, r2
        if p is None:
            i = t._append(row[:3], r, -1, 0, ax / r, FRONT, tag)
        else:
            i = t.add(p, row[:3], r, True, ax / r, FRONT, tag)
        for j in {i, int(t.M[i])}:
            t.J[j] = row[6:8] if len(row) > 6 else (0 if structure else WHOLE, 0)
        return i
    k, last = None, {}
    for tag in ('torso', 'neck', 'head'):
        for row in spec[tag]:
            if tag == 'head':
                base = t.C[last['neck']]
                row = (*(base + (np.array(row[:3]) - base) * head), *row[3:])
            last['upper'] = k if tag == 'torso' else last['upper']
            k = last[tag] = put(k, row, tag, head if tag == 'head' else 1.0)
    k = last['upper']
    for tag in ('shoulder', 'arm'):
        for row in spec[tag]:
            k = put(k, row, tag)
    hand_figure(t, k, spec['hand'], *spec['fingers'])
    k = 0
    for tag in ('hip', 'leg'):
        for row in spec[tag]:
            k = last[tag] = put(k, row, tag)
            last.setdefault('first_' + tag, k)
    foot_figure(t, k, *spec['foot'])
    for i in range(len(t)):
        if t.T[i] in ('hand', 'foot'):
            t.J[i] = (JOINED, 0)
    for name, tag, x, y, z, r, s, sign in spec['bits']:
        host = last['first_hip'] if tag == 'hip' else last['torso']
        t.add_volume(host, (x, y, z), r, True, sign, s, FRONT, name)
    t.C[:, 2] -= t.bounds()[0][2]
    return t
