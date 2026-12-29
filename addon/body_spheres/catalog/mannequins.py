# SPDX-License-Identifier: MIT
"""Maniquíes con juntas, hechos solo con esferas."""
import numpy as np

from ..core.pieces import FRONT_ARC, SLOPE
from ..core.tree import Tree
from .extremities import foot_figure, hand_figure

# Cada parte es una lista de esferas: (x, y, z, radio, separación[, corte, arco]) con la
# altura total = 1. Con separación, la esfera lleva una hermana igual a cada lado: así se
# ensancha el torso sin achatar nada. Solo hay junta donde se marca CUT.
# FRONT_ARC corta con el arco solo por delante. SLOPE, en la cadera: la ingle sube con
# esa inclinación, en radianes.
# `extra`: esferas hijas (parte y número de la que nace, parte, x, y, z, radio).
# `notches`: huecos (parte y número, nombre, x, y, z, radio).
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
        name="Musa", about="Cabeza en huevo, ingle alta y pies lisos de puntillas", curve=1.0,
        torso=((0, .012, .545, .0500, 0), (0, .010, .590, .0572, 0),
               (0, .004, .632, .0448, 0, CUT, -.35), (0, 0, .662, .0411, 0),
               (0, -.002, .690, .0444, 0, CUT, .08), (0, -.018, .738, .0582, 0),
               (0, -.004, .775, .0500, .013, FRONT_ARC, .44), (0, .011, .806, .0380, .017),
               (0, .014, .814, .0230, 0)),
        neck=((0, .012, .848, .0197, 0, CUT, 0), (0, .004, .900, .0182, 0)),
        head=((0, .003, .938, .0520, 0, CUT, 0), (0, -.013, .907, .0405, 0)),
        shoulder=((.074, .010, .808, .0250, 0), (.090, .010, .800, .0289, 0)),
        arm=((.102, .010, .776, .0290, 0, CUT, -.65), (.110, .011, .738, .0260, 0),
             (.124, .013, .690, .0190, 0), (.131, .013, .664, .0160, 0, CUT, 0),
             (.138, .006, .628, .0242, 0), (.143, -.004, .578, .0160, 0),
             (.148, -.012, .520, .0108, 0, CUT, 0)),
        hip=((.050, .014, .567, .0517, 0, SLOPE, .95),),
        leg=((.055, .025, .510, .0593, 0), (.056, .001, .440, .0505, 0),
             (.048, -.004, .385, .0399, 0), (.038, -.005, .326, .0272, 0, CUT, 0),
             (.043, .010, .262, .0340, 0), (.037, .012, .180, .0200, 0),
             (.032, .008, .101, .0116, 0, CUT, 0)),
        hand=.0215, fingers=(1.0, 0.92), foot=(0.88, 0.62, False), extra=()),
    'TITAN': dict(
        name="Titán", about="Pecho en barril, pectorales en visera y muescas en codos y rodillas", curve=0.35,
        torso=((0, .012, .520, .0500, 0), (0, .008, .570, .0540, .016),
               (0, .004, .606, .0500, .017, CUT, -.08), (0, .002, .646, .0470, .018),
               (0, 0, .685, .0490, .017, CUT, .08), (0, -.016, .716, .0590, .023),
               (0, -.004, .746, .0680, .031, FRONT_ARC, .42), (0, .004, .782, .0630, .047),
               (0, .016, .806, .0350, 0)),
        neck=((0, .016, .850, .0295, 0, CUT, 0), (0, .006, .905, .0265, 0)),
        head=((0, .002, .938, .0545, 0, CUT, 0), (0, -.016, .904, .0427, 0)),
        shoulder=((.112, .006, .798, .0350, 0), (.132, .007, .784, .0399, 0)),
        arm=((.143, .008, .752, .0387, 0, CUT, -.65), (.150, .009, .704, .0354, 0),
             (.157, .013, .655, .0240, 0), (.160, .013, .630, .0212, 0, CUT, 0),
             (.165, .006, .594, .0327, 0), (.167, -.004, .545, .0197, 0),
             (.169, -.012, .484, .0131, 0, CUT, 0)),
        hip=((.048, .012, .535, .0508, 0, SLOPE, .92),),
        leg=((.053, .012, .475, .0509, 0), (.054, .002, .410, .0472, 0),
             (.050, -.004, .340, .0339, 0), (.048, -.006, .286, .0262, 0, CUT, 0),
             (.052, .008, .222, .0375, 0), (.050, .012, .140, .0212, 0),
             (.048, .010, .058, .0122, 0, CUT, 0)),
        hand=.027, fingers=(0.9, 1.08), foot=(1.0, 0, False), extra=(),
        notches=(("arm", 3, "Muesca del codo", .160, -.016, .632, .017),
              ("leg", 3, "Muesca de la rodilla", .048, .030, .288, .019))),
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
    for part, n, name, x, y, z, r in spec.get('notches', ()):
        t.add_volume(made[part][n], (x, y, z), r, True, -1, name=name)
    t.C[:, 2] -= t.bounds()[0][2]
    return t
