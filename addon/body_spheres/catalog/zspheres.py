# SPDX-License-Identifier: MIT
"""Figuras hechas solo con esferas.

Cada rama es (de dónde nace, parte, esferas). Una esfera es (x, y, z, radio) con
la altura total = 1, mirando a -Y; solo se escribe el lado +X. El origen es
(rama, número de esfera) y la primera rama empieza en la raíz."""
import numpy as np

from ..anatomy import volumes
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
           'heel': (('instep', 0), 'foot', ((x, y + .010 * s, .0195 * s, .0190 * s),))}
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


def _beast():
    """Encorvado: el lomo sube por una cadena de masas crecientes, no por una sola bola."""
    wrist = (.600, -.170, .650, .048)
    out = {
        'torso': (None, 'torso', ((0, .120, .800, .125), (0, .105, .940, .132), (0, .060, 1.085, .185),
                                  (0, -.010, 1.240, .215), (0, -.170, 1.410, .150))),
        'lat': (('torso', 3), 'torso', ((.095, .026, 1.240, .162),)),
        'pec': (('torso', 3), 'torso', ((.080, -.100, 1.225, .140),)),
        'neck': (('torso', -1), 'neck', ((0, -.310, 1.380, .130), (0, -.410, 1.290, .115))),
        'head': (('neck', -1), 'head', ((0, -.520, 1.215, .108), (0, -.640, 1.120, .070), (0, -.735, 1.045, .060))),
        'horn': (('head', 0), 'horn', ((.095, -.500, 1.290, .044), (.200, -.520, 1.345, .040),
                                       (.285, -.580, 1.450, .032), (.275, -.650, 1.570, .021),
                                       (.215, -.720, 1.640, .007))),
        'shoulder': (('torso', -1), 'shoulder', ((.190, -.125, 1.420, .128), (.330, -.070, 1.365, .132))),
        'arm': (('shoulder', -1), 'arm', ((.415, -.020, 1.230, .110), (.475, .005, 1.110, .087),
                                          (.515, .005, 1.005, .068), (.545, -.045, .900, .080),
                                          (.575, -.110, .770, .066), wrist)),
        'hip': (('torso', 0), 'hip', ((.105, .130, .725, .130),)),
        'leg': (('hip', -1), 'leg', ((.155, .015, .605, .110), (.185, -.075, .510, .085), (.205, -.120, .420, .071),
                                     (.210, -.070, .335, .069), (.213, .000, .250, .056), (.216, .055, .165, .041),
                                     (.216, .070, .100, .038))),
        'foot': (('leg', -1), 'foot', ((.216, .030, .058, .050),)),
        'hoof0': (('foot', 0), 'foot', ((.186, -.045, .042, .040), (.176, -.115, .026, .026))),
        'hoof1': (('foot', 0), 'foot', ((.250, -.045, .042, .040), (.262, -.115, .026, .026))),
        'tail': (('torso', 0), 'tail', ((0, .260, .850, .038), (0, .335, .740, .025), (0, .355, .600, .018),
                                        (0, .365, .490, .034), (0, .370, .420, .010))),
    }
    aim = np.array(wrist[:3]) - (.575, -.110, .770)
    for k, (origin, tag, rows) in _hand(.088, wrist[:3], aim).items():
        out[k] = (('arm', -1) if origin == 'wrist' else origin, tag, rows)
    return out


BODIES = {
    'WOMAN': ("Mujer", "Reloj de arena, con el pecho en esferas hijas", _body(
        torso=((0, .008, .540, .0560), (0, .004, .618, .0430), (0, .000, .674, .0500), (0, -.002, .726, .0560),
               (0, .006, .790, .0420)),
        neck=((0, .014, .832, .0245), (0, .006, .874, .0190)),
        head=((0, -.014, .906, .0310), (0, .002, .950, .0490)),
        shoulder=((.044, .011, .803, .0255), (.083, .012, .786, .0275)),
        arm=((.101, .012, .744, .0255), (.110, .013, .694, .0215), (.119, .014, .655, .0178),
             (.124, .013, .626, .0165), (.131, .006, .594, .0195), (.140, -.004, .548, .0150),
             (.147, -.012, .508, .0112)),
        hip=((.041, .027, .503, .0525),),
        leg=((.053, .009, .438, .0470), (.052, .000, .372, .0365), (.049, -.004, .322, .0300),
             (.047, -.006, .286, .0272), (.046, .002, .252, .0282), (.045, .011, .212, .0300),
             (.044, .014, .150, .0205), (.043, .013, .100, .0150), (.042, .012, .056, .0135)),
        hand=.0215, foot=.92,
        extra={'chest': (('torso', 3), 'torso', ((.029, -.043, .722, .0290),))})),
    'MAN': ("Hombre", "Espalda ancha, con pectorales y dorsales como esferas hijas", _body(
        torso=((0, .008, .534, .0540), (0, .004, .608, .0510), (0, .001, .664, .0610), (0, -.002, .724, .0650),
               (0, .006, .797, .0480)),
        neck=((0, .014, .836, .0335), (0, .006, .878, .0275)),
        head=((0, -.016, .906, .0350), (0, .002, .948, .0510)),
        shoulder=((.056, .011, .805, .0350), (.106, .012, .786, .0375)),
        arm=((.130, .012, .738, .0345), (.142, .014, .684, .0295), (.151, .015, .644, .0235),
             (.156, .014, .614, .0215), (.163, .006, .580, .0265), (.171, -.004, .534, .0200),
             (.178, -.012, .492, .0145)),
        hip=((.041, .024, .499, .0515),),
        leg=((.055, .008, .434, .0490), (.054, .000, .370, .0395), (.053, -.004, .320, .0330),
             (.052, -.006, .286, .0302), (.052, .002, .252, .0315), (.051, .012, .212, .0340),
             (.050, .015, .150, .0235), (.049, .014, .102, .0170), (.048, .012, .058, .0150)),
        hand=.0262, foot=1.02,
        extra={'chest': (('torso', 3), 'torso', ((.034, -.026, .746, .0405),)),
               'lat': (('torso', 3), 'torso', ((.034, .011, .730, .0465),))})),
    'BEAST': ("Minotauro", "Encorvado, con lomo, pecho y cuernos; la cabeza cuelga por delante", _beast()),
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
    if kind in BODIES:
        volumes.add_sockets(t)
    t.C[:, 2] -= t.bounds()[0][2]
    return t
