# SPDX-License-Identifier: MIT
"""Figuras hechas solo con esferas.

Cada rama es (de dónde nace, parte, esferas). Una esfera es (x, y, z, radio) con
la altura total = 1, mirando a -Y; solo se escribe el lado +X. El origen es
(rama, número de esfera) y la primera rama empieza en la raíz."""
import numpy as np

from ..anatomy.labels import FRONT
from ..core.review import review
from ..core.tree import Tree
from . import animals


def _hand(scale, wrist, aim):
    """Base de la palma, de donde sale el pulgar, y nudillos, de donde salen los otros
    cuatro dedos: con los cinco en una sola esfera sus caras se aprietan.
    `aim`: dirección del antebrazo."""
    d = np.array(aim, float) / np.linalg.norm(aim)
    b = np.array([0, 1.0, 0]) - d * d[1]
    b /= np.linalg.norm(b)
    side = np.cross(d, b)           # hacia el cuerpo
    side = side if side[0] < 0 else -side

    def at(along, back, inward, r):
        return (*(np.array(wrist) + (d * along + b * back + side * inward) * scale), r * scale)
    out = {'palm': ('wrist', 'hand', (at(.42, -.02, .04, .47), at(1.36, .02, .02, .56)))}
    for n, (y, start, long, r) in enumerate(((-.66, 1.78, 1.62, .235), (-.22, 1.90, 1.86, .245),
                                            (.23, 1.84, 1.70, .235), (.66, 1.62, 1.34, .205))):
        fan = y * .16
        out[f'finger{n}'] = (('palm', 1), 'hand', (
            at(start, y, -.04, r * 1.18), at(start + long * .46, y + fan * .5, .06, r),
            at(start + long * .76, y + fan * .8, .20, r * .92), at(start + long, y + fan, .36, r * .74)))
    out['thumb'] = (('palm', 0), 'hand', (
        at(.98, -.84, .26, .33), at(1.74, -1.22, .40, .28), at(2.26, -1.38, .52, .215)))
    return out


def _foot(s, ankle):
    """Tarso, con el talón detrás y la bola delante, y cinco dedos."""
    x, y, _ = ankle
    out = {'instep': ('ankle', 'foot', ((x + .002 * s, y - .009 * s, .029 * s, .0235 * s),
                                        (x + .008 * s, y - .070 * s, .0175 * s, .0205 * s))),
           'heel': (('instep', 0), 'foot', ((x, y + .013 * s, .021 * s, .0215 * s),))}
    for n, (dx, dy, r) in enumerate(((-.013, -.1060, .0105), (.0010, -.1075, .0082), (.0120, -.1040, .0076),
                                     (.0215, -.0975, .0071), (.0300, -.0890, .0068))):
        bx, by = x + .008 * s, y - .070 * s
        tip = np.array([x + dx * s, y + dy * s])
        base = np.array([bx, by]) + (tip - (bx, by)) * .62 + np.array([dx * .18 * s, 0])
        out[f'toe{n}'] = (('instep', 1), 'foot', ((*base, r * 1.12 * s, r * s * 1.05), (*tip, r * .95 * s, r * .92 * s)))
    return out


def _body(torso, neck, head, arm, leg, hand, foot, shoulder, hip, extra):
    out = {'torso': (None, 'torso', torso), 'neck': (('torso', -1), 'neck', neck),
           'head': (('neck', -1), 'head', head), 'shoulder': (('torso', -1), 'shoulder', shoulder),
           'arm': (('shoulder', -1), 'arm', arm), 'hip': (('torso', 0), 'hip', hip),
           'leg': (('hip', -1), 'leg', leg), **extra}
    w, e = np.array(arm[-1][:3]), np.array(arm[-2][:3])
    alias = {'wrist': ('arm', -1), 'ankle': ('leg', -1)}
    for k, (origin, tag, rows) in {**_hand(hand, w, w - e), **_foot(foot, leg[-1][:3])}.items():
        out[k] = (alias.get(origin, origin), tag, rows)
    return out


BODIES = {
    'WOMAN': ("Mujer", "Reloj de arena, con pecho y glúteos como esferas hijas", _body(
        torso=((0, .008, .538, .0590), (0, .004, .626, .0425), (0, -.002, .702, .0600), (0, .006, .782, .0480)),
        neck=((0, .014, .832, .0240), (0, .006, .876, .0185)),
        head=((0, -.012, .906, .0330), (0, .002, .948, .0520)),
        shoulder=((.050, .010, .797, .0270), (.090, .012, .782, .0290)),
        arm=((.107, .012, .715, .0225), (.124, .015, .640, .0165), (.130, .005, .604, .0205),
             (.147, -.012, .512, .0112)),
        hip=((.045, .010, .503, .0490),),
        leg=((.053, .003, .430, .0450), (.050, -.003, .345, .0340), (.046, -.006, .286, .0275),
             (.045, .011, .226, .0312), (.043, .013, .140, .0185), (.042, .012, .056, .0135)),
        hand=.0215, foot=.92,
        extra={'chest': (('torso', 2), 'torso', ((.032, -.040, .716, .0300),)),
               'glute': (('torso', 0), 'torso', ((.030, .046, .498, .0400),))})),
    'MAN': ("Hombre", "Espalda ancha, con pectorales y dorsales como esferas hijas", _body(
        torso=((0, .008, .532, .0540), (0, .004, .622, .0510), (0, .000, .696, .0640), (0, .006, .780, .0550)),
        neck=((0, .014, .834, .0330), (0, .006, .878, .0255)),
        head=((0, -.014, .905, .0370), (0, .002, .946, .0540)),
        shoulder=((.066, .010, .797, .0360), (.120, .012, .782, .0390)),
        arm=((.138, .012, .706, .0310), (.155, .015, .632, .0215), (.161, .005, .594, .0275),
             (.178, -.012, .497, .0145)),
        hip=((.044, .012, .502, .0500),),
        leg=((.055, .004, .428, .0480), (.053, -.003, .345, .0370), (.051, -.006, .286, .0305),
             (.051, .012, .226, .0355), (.049, .013, .140, .0210), (.048, .012, .058, .0150)),
        hand=.0262, foot=1.02,
        extra={'chest': (('torso', 2), 'torso', ((.030, -.030, .738, .0400),)),
               'lat': (('torso', 2), 'torso', ((.043, .010, .722, .0410),)),
               'glute': (('torso', 0), 'torso', ((.030, .047, .495, .0390),))})),
}


def _grow(branches):
    t, made = Tree(), {}
    for name, (origin, tag, rows) in branches.items():
        p = made[origin[0]][origin[1]] if origin else None
        made[name] = []
        for x, y, z, r in rows:
            q = FRONT if tag == 'foot' else None
            p = t._append((x, y, z), r, -1, 0, tag=tag) if p is None else t.add(p, (x, y, z), r, True, q=q, tag=tag)
            made[name].append(p)
    return t


CREATURES = {
    'BEAST': ("Minotauro", "Una masa enorme en la espalda; el resto son cadenas que salen de ella"),
    'FOX': ("Zorro", "Cuadrúpedo ágil con cola gruesa"),
    'DOG': ("Perro", "Base para gatos, caballos o lobos"),
    'SPIDER': ("Araña", "Ocho patas desde una sola esfera"),
    'OCTOPUS': ("Pulpo", "Tentáculos como cadenas largas"),
}

FIGURES = {**{k: v[:2] for k, v in BODIES.items()}, **CREATURES}


def figure(kind='WOMAN'):
    t = _grow(BODIES[kind][2]) if kind in BODIES else animals.ANIMALS[kind][2]().only_spheres()
    for i, key in review(t):        # rodillas muy cerradas de las criaturas
        if key == 'SHARP':
            t.support(i, True)
    t.C[:, 2] -= t.bounds()[0][2]
    return t
