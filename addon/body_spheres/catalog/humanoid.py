# SPDX-License-Identifier: MIT
"""Figura humana de la que salen las piezas incluidas."""
import numpy as np

from ..anatomy.labels import FRONT
from ..core.tree import Tree


def humanoid(fingers=4, height=1.75):
    """Figura en pose A mirando a -Y. `fingers`: dedos sin contar el pulgar;
    0 = manopla."""
    t = Tree()
    hd = height / 7.5
    u = height

    def N(parent, x, y, z, r, tag, shape=(1, 1, 1), q=None):
        co = np.array([x, y, z]) * u
        if parent is None:
            i = t._append(co, r * u, -1, 0, shape, FRONT, tag)
            return i
        return t.add(parent, co, r * u, True, shape, q, tag)

    def tilt(a):        # a > 0: la parte de arriba se va hacia delante
        return (np.cos(a / 2), np.sin(a / 2), 0, 0)

    # Dos masas (caja torácica y pelvis) inclinadas en sentido contrario y
    # unidas por una cintura estrecha: de ahí sale el perfil en S
    pelvis = N(None, 0, .003, .532, .069, 'torso', (1.18, .86, .90), tilt(.16))
    waist = N(pelvis, 0, -.006, .606, .057, 'torso', (1.16, .84, 1), tilt(.05))
    ribs = N(waist, 0, -.003, .664, .067, 'torso', (1.20, .86, 1), tilt(-.08))
    chest = N(ribs, 0, .010, .734, .074, 'torso', (1.24, .90, 1.10), tilt(-.22))
    base = N(chest, 0, .024, .814, .036, 'torso', (1.20, 1, 1), tilt(.2))
    neck = N(base, 0, .008, .862, .031, 'neck')
    z0 = height - hd
    head = t.add(neck, (0, .02 * hd, z0 + .61 * hd), .385 * hd, True,
                 (.90, 1.10, 1.01), FRONT, 'head')
    t.add(head, (0, -.16 * hd, z0 + .25 * hd), .25 * hd, True,
          (.98, 1.02, .95), FRONT, 'head')

    # Brazo: codo algo atrás, masa del antebrazo junto al codo
    clav = N(chest, .053, .016, .790, .036, 'shoulder')
    sh = N(clav, .104, .020, .781, .0355, 'shoulder')
    arm = N(sh, .134, .018, .706, .0300, 'arm', (.92, 1.08, 1))
    elbow = N(arm, .168, .024, .622, .0225, 'arm')
    fore = N(elbow, .183, .014, .583, .0262, 'arm', (.95, 1.08, 1))
    taper = N(fore, .206, -.003, .530, .0192, 'arm', (.90, 1.08, 1))
    wrist = N(taper, .227, -.016, .482, .0148, 'arm', (.80, 1.2, 1))
    palm = N(wrist, .241, -.014, .447, .022, 'hand', (.52, 1.18, 1.05))
    d = np.array([.34, -.06, -.94])
    rows = {4: ((-.025, .044, .0066), (-.0085, .050, .0068),
                (.0085, .047, .0066), (.0245, .037, .0056)),
            3: ((-.023, .042, .0086), (0, .046, .0090), (.023, .040, .0084))}
    if fingers in rows:
        for y, ln, r in rows[fingers]:
            p0 = np.array([.247, -.014 + y, .425])
            k = N(palm, *p0, r * 1.12, 'hand')
            fan = d + (0, y * 9, 0)         # abanico: los dedos no se tocan
            k = N(k, *(p0 + fan * ln * .55), r, 'hand')
            N(k, *(p0 + fan * ln), r * .85, 'hand')
        r = .0085 if fingers == 4 else .0105
    else:
        k = N(palm, .254, -.016, .412, .021, 'hand', (.55, 1.15, 1))
        N(k, .262, -.018, .388, .017, 'hand', (.55, 1.1, 1))
        r = .0105
    k = N(palm, .237, -.040, .440, r, 'hand')
    N(k, .239, -.057, .414, r * .85, 'hand')

    # Pierna: muslo hacia delante, gemelo alto y hacia atrás
    hip = N(pelvis, .050, .012, .486, .056, 'hip', (.96, 1.05, 1))
    thigh = N(hip, .060, -.004, .402, .049, 'leg', (.95, 1.08, 1))
    low = N(thigh, .065, -.011, .326, .037, 'leg')
    knee = N(low, .067, -.008, .277, .0312, 'leg')
    calf = N(knee, .069, .016, .216, .0350, 'leg', (.94, 1.05, 1))
    shin = N(calf, .070, .020, .126, .0232, 'leg')
    ankle = N(shin, .070, .017, .046, .0172, 'foot')
    N(ankle, .070, .035, .0195, .0190, 'foot')
    arch = N(ankle, .072, .000, .0245, .0215, 'foot', (.95, .95, 1.1))
    ball = N(arch, .078, -.055, .0155, .0215, 'foot', (1.25, .70, 1))
    N(ball, .081, -.090, .0105, .0170, 'foot', (1.30, .60, 1))
    return t.rounded(whole=set(t.T))
