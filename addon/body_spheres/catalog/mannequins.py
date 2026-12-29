# SPDX-License-Identifier: MIT
"""Maniquíes con juntas, hechos solo con esferas."""
import numpy as np

from ..core.pieces import SLOPE
from ..core.tree import Tree
from .extremities import foot_figure, hand_figure

# Cada parte es una lista de esferas: (x, y, z, radio, separación[, corte, arco]) con la
# altura total = 1. Con separación, la esfera lleva una hermana igual a cada lado: así se
# ensancha el torso sin achatar nada. Solo hay junta donde se marca CUT.
# SLOPE, en la cadera: la ingle sube con esa inclinación, en radianes.
# `extra`: esferas hijas (parte y número de la que nace, parte, x, y, z, radio).
CUT, WHOLE, JOINED = 1, -1, -2


FIGURES = {
    'HEROINE': dict(
        name="Heroína", about="Reloj de arena, caderas y muslos marcados, de puntillas", curve=1.0,
        torso=((0, .012, .543, .0580, .020), (0, .008, .592, .0490, .018),
               (0, .004, .632, .0400, .010, CUT, -.35), (0, 0, .660, .0370, .010),
               (0, -.002, .690, .0480, 0, CUT, .10), (0, -.013, .738, .0620, 0),
               (0, -.004, .772, .0490, .021, CUT, .36), (0, .006, .800, .0360, .024),
               (0, .012, .828, .0290, 0)),
        neck=((0, .010, .855, .0197, 0), (0, .006, .902, .0187, 0)),
        head=((0, 0, .944, .0527, 0, CUT, 0), (0, -.020, .896, .0342, 0)),
        shoulder=((.076, .008, .800, .0260, 0), (.098, .009, .781, .0305, 0)),
        arm=((.112, .010, .738, .0245, 0, CUT, 0), (.120, .011, .704, .0212, 0),
             (.131, .013, .664, .0165, 0, CUT, 0), (.137, .006, .632, .0245, 0),
             (.143, -.004, .578, .0160, 0), (.148, -.012, .522, .0108, 0, CUT, 0)),
        hip=((.045, .012, .519, .0554, 0),),
        leg=((.053, .006, .455, .0537, 0), (.049, -.004, .394, .0415, 0),
             (.038, -.005, .326, .0270, 0, CUT, 0), (.044, .012, .264, .0337, 0),
             (.037, .012, .180, .0195, 0), (.032, .008, .101, .0116, 0, CUT, 0)),
        hand=.0215, fingers=(1.0, 0.92), foot=(0.88, 0.62), extra=(('hip', 0, 'hip', .041, .044, .528, .0465),)),
    'HERO': dict(
        name="Héroe", about="Espalda en V, gemelos y antebrazos en rombo", curve=0.35,
        torso=((0, .010, .533, .0560, .018), (0, .006, .574, .0520, .018),
               (0, .004, .606, .0490, .017, CUT, -.10), (0, .001, .646, .0470, .018),
               (0, 0, .688, .0490, .020, CUT, .10), (0, -.010, .728, .0630, .029),
               (0, -.006, .762, .0620, .045, CUT, .30), (0, .006, .796, .0470, .055),
               (0, .012, .834, .0340, .014)),
        neck=((0, .012, .858, .0290, 0), (0, .008, .905, .0265, 0)),
        head=((0, 0, .944, .0547, 0, CUT, 0), (0, -.022, .895, .0377, 0)),
        shoulder=((.106, .006, .796, .0360, 0), (.130, .007, .772, .0395, 0)),
        arm=((.146, .009, .724, .0340, 0, CUT, 0), (.151, .009, .692, .0329, 0),
             (.159, .013, .640, .0202, 0, CUT, 0), (.164, .006, .602, .0322, 0),
             (.166, -.004, .548, .0197, 0), (.168, -.012, .488, .0131, 0, CUT, 0)),
        hip=((.043, .010, .513, .0516, 0),),
        leg=((.052, .004, .448, .0522, 0), (.051, -.004, .370, .0407, 0),
             (.048, -.006, .290, .0262, 0, CUT, 0), (.051, .010, .222, .0377, 0),
             (.049, .012, .140, .0212, 0), (.048, .010, .060, .0122, 0, CUT, 0)),
        hand=.027, fingers=(0.9, 1.08), foot=(1.0, 0), extra=(('hip', 0, 'hip', .038, .040, .520, .0410), ('torso', 7, 'torso', .052, .014, .812, .0270))),
    'MUSE': dict(
        name="Musa", about="Bailarina: cabeza grande, piernas largas, mallas cortas y manguitos", curve=1.0,
        torso=((0, .010, .530, .0500, .016), (0, .006, .575, .0530, 0),
               (0, .002, .622, .0450, 0, CUT, .20), (0, 0, .665, .0460, 0),
               (0, -.008, .712, .0530, 0), (0, -.004, .755, .0470, .020, CUT, -.25),
               (0, .006, .795, .0360, .026), (0, .012, .820, .0240, 0)),
        neck=((0, .012, .846, .0185, 0), (0, .004, .885, .0175, 0)),
        head=((0, .004, .932, .0570, 0, CUT, 0), (0, -.016, .904, .0420, 0)),
        shoulder=((.076, .008, .792, .0250, 0), (.093, .009, .780, .0275, 0)),
        arm=((.108, .010, .737, .0235, 0), (.117, .012, .700, .0205, 0, CUT, 0),
             (.128, .013, .655, .0165, 0, CUT, 0), (.135, .006, .615, .0215, 0),
             (.143, -.006, .560, .0170, 0, CUT, 0), (.149, -.012, .515, .0115, 0, CUT, 0)),
        hip=((.046, .012, .512, .0500, 0, SLOPE, .45),),
        leg=((.051, .012, .455, .0470, 0), (.051, .004, .385, .0390, 0, CUT, 0),
             (.049, -.002, .335, .0310, 0), (.047, -.004, .285, .0255, 0, CUT, 0),
             (.048, .010, .225, .0310, 0), (.046, .013, .140, .0195, 0),
             (.045, .012, .065, .0125, 0, CUT, 0)),
        hand=.0220, fingers=(1.0, .94), foot=(.92, .12, False), extra=()),
    'TITAN': dict(
        name="Titán", about="Forzudo rechoncho: tronco de tonel, piernas cortas y guanteletes", curve=.8,
        torso=((0, .010, .455, .0610, .030), (0, .004, .505, .0670, .028),
               (0, -.004, .560, .0720, .027, CUT, -.15), (0, -.007, .592, .0750, .028),
               (0, -.008, .624, .0770, .031), (0, -.007, .654, .0770, .036),
               (0, -.005, .684, .0740, .042, CUT, -.25), (0, -.001, .712, .0680, .048),
               (0, .004, .742, .0590, .053),
               (0, .012, .785, .0400, .012)),
        neck=((0, .012, .812, .0360, 0), (0, .004, .848, .0320, 0)),
        head=((0, .002, .914, .0650, 0, CUT, 0), (0, -.022, .882, .0500, 0)),
        shoulder=((.125, .004, .742, .0450, 0), (.156, .005, .724, .0480, 0)),
        arm=((.178, .008, .674, .0390, 0), (.190, .010, .627, .0330, 0, CUT, 0),
             (.201, .011, .582, .0270, 0, CUT, 0), (.209, .004, .530, .0410, 0),
             (.215, -.006, .470, .0380, 0), (.219, -.014, .420, .0230, 0, CUT, 0)),
        hip=((.058, .010, .430, .0590, 0, SLOPE, .35),),
        leg=((.066, .008, .360, .0560, 0), (.067, .002, .300, .0460, 0, CUT, 0),
             (.067, -.004, .235, .0330, 0, CUT, 0), (.069, .008, .185, .0420, 0),
             (.068, .012, .115, .0320, 0), (.067, .010, .058, .0190, 0, CUT, 0)),
        hand=.0330, fingers=(.9, 1.10), foot=(1.25, 0, False), extra=()),
}


def mannequin(kind='HEROINE', exaggeration=1.0, head=1.0):
    spec = FIGURES[kind]
    t, made = Tree(), {}
    sizes = [r[3] for k in ('arm', 'leg') for r in spec[k]]
    mean = float(np.exp(np.mean(np.log(sizes))))

    def sisters(i, dx):
        j = t._append(t.C[i] + (dx, 0, 0), t.R[i], i, tag=t.T[i], cut=(JOINED, 0))
        t._append_mirror(j, i)

    def grow(p, tag, scale=1.0):
        for x, y, z, r, side, *seam in spec[tag]:
            co, r = np.array([x, y, z]), r * scale
            if tag == 'head':
                base = t.C[made['neck'][-1]]
                co = base + (co - base) * head
            elif tag in ('arm', 'leg'):
                r = mean * (r / mean) ** exaggeration
            p = t._append(co, r, -1, 0, tag=tag) if p is None else t.add(p, co, r, True, tag=tag)
            for j in {p, int(t.M[p])}:
                t.J[j] = seam or (WHOLE, 0)
            if side:
                sisters(p, side)
            made.setdefault(tag, []).append(p)
        return p
    top = grow(None, 'torso')
    grow(grow(top, 'neck'), 'head', head)
    # los hombros nacen de la penúltima esfera del torso, la última ancha
    hand_figure(t, grow(grow(made['torso'][-2], 'shoulder'), 'arm'), spec['hand'], *spec['fingers'])
    foot_figure(t, grow(grow(0, 'hip'), 'leg'), *spec['foot'])
    for i in range(len(t)):
        if t.T[i] in ('hand', 'foot'):
            t.J[i] = (JOINED, 0)
    for part, n, tag, x, y, z, r in spec['extra']:
        i = t.add(made[part][n], (x, y, z), r, True, tag=tag)
        for j in {i, int(t.M[i])}:
            t.J[j] = (JOINED, 0)
    t.C[:, 2] -= t.bounds()[0][2]
    return t
