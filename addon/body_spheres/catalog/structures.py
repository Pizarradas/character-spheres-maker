# SPDX-License-Identifier: GPL-3.0-or-later
"""Cuerpos en dos capas: estructura y volúmenes."""
from ..anatomy.volumes import add_muscles
from .mannequins import mannequin

# Cuerpos en dos capas: aquí solo hay una esfera por articulación; la forma la
# ponen los volúmenes, que acompañan a la estructura al posar.
STRUCTURES = {
    'WOMAN': dict(
        name="Mujer", about="Una esfera por articulación, cadera ancha",
        torso=((0, .010, .534, .064, .052, .050), (0, .000, .636, .0455, .037, .036),
               (0, -.004, .738, .0610, .050, .056), (0, .014, .824, .0280, .025, .017)),
        neck=((0, .004, .872, .0180, .0195, .018),),
        head=((0, .000, .944, .0470, .059, .056), (0, -.020, .896, .0325, .036, .029)),
        shoulder=((.050, .008, .792, .0290, .028, .024), (.092, .010, .784, .0270, .029, .028)),
        arm=((.126, .017, .641, .0150, .0165, .016), (.149, -.010, .512, .0098, .0120, .011)),
        hip=((.044, .012, .500, .0470, .054, .050),),
        leg=((.045, -.006, .284, .0255, .0285, .028), (.042, .012, .062, .0120, .0140, .012)),
        hand=.0220, fingers=(1.0, .94), foot=(.90, 0), muscles='WOMAN',
        bits=()),
    'MAN': dict(
        name="Hombre", about="Una esfera por articulación, espalda ancha",
        torso=((0, .008, .532, .060, .052, .048), (0, .002, .632, .0565, .043, .038),
               (0, -.002, .742, .0880, .058, .060), (0, .014, .828, .0400, .030, .019)),
        neck=((0, .006, .874, .0245, .0250, .018),),
        head=((0, .000, .944, .0490, .061, .056), (0, -.022, .895, .0375, .038, .030)),
        shoulder=((.072, .008, .796, .0380, .034, .029), (.126, .010, .784, .0360, .039, .036)),
        arm=((.158, .017, .637, .0190, .0210, .019), (.180, -.010, .502, .0128, .0155, .013)),
        hip=((.042, .010, .500, .0430, .052, .048),),
        leg=((.051, -.006, .284, .0280, .0310, .030), (.050, .012, .062, .0135, .0155, .013)),
        hand=.0262, fingers=(.9, 1.06), foot=(1.0, 0), muscles='MAN', bits=()),
}


# nombre, parte, posición a lo largo, (afuera, atrás), tamaño, forma, signo
LIMB_MASSES = (
    ("Deltoides", 'arm', .07, (.20, 0), 1.10, (.95, 1.08, 1.55), 1),
    ("Bíceps", 'arm', .30, (0, -.38), .98, (.95, .90, 2.0), 1),
    ("Tríceps", 'arm', .27, (.10, .42), 1.0, (1.0, .85, 2.2), 1),
    ("Antebrazo", 'arm', .63, (.14, -.04), 1.10, (.95, 1.0, 2.1), 1),
    ("Glúteo", 'hip', 1, (0, .40), .92, (1.0, .95, 1.05), 1),
    ("Vasto externo", 'leg', .20, (.34, -.06), .84, (.78, 1.0, 2.3), 1),
    ("Recto femoral", 'leg', .27, (.04, -.36), .86, (1.05, .85, 2.4), 1),
    ("Isquiotibiales", 'leg', .28, (-.04, .38), .82, (1.05, .85, 2.3), 1),
    ("Rótula", 'leg', .570, (0, -.50), .62, (.95, .75, 1.1), 1),
    ("Gemelo", 'leg', .70, (.03, .44), 1.04, (1.08, .92, 2.25), 1),
)


MASSES = {
    'WOMAN': LIMB_MASSES + (
        ("Costillas", 'torso', .62, (.34, .06), .74, (.85, 1.05, 1.5), 1),
        ("Pectoral", 'torso', .78, (.46, -.46), .52, (1.10, .72, 1.05), 1),
        ("Pecho", 'torso', .675, (.45, -.70), .60, (1.02, .84, 1.0), 1),
        ("Trapecio", 'torso', .92, (.42, .30), .78, (1.4, .75, .9), 1),
        ("Vientre", 'torso', .17, (.18, -.34), .72, (1.0, .80, 1.3), 1)),
    'MAN': LIMB_MASSES + (
        ("Dorsal", 'torso', .62, (.52, .18), .72, (.80, .95, 1.6), 1),
        ("Pectoral", 'torso', .73, (.42, -.56), .62, (1.22, .62, .88), 1),
        ("Trapecio", 'torso', .92, (.48, .30), .88, (1.5, .75, .9), 1),
        ("Abdomen", 'torso', .30, (.18, -.52), .56, (.95, .70, 2.0), 1)),
}


def structured(kind='WOMAN', volumes=True):
    """Estructura limpia y, si se pide, su capa de volúmenes."""
    t = mannequin(kind, spec=STRUCTURES[kind])
    if volumes:
        add_muscles(t, 1.0, MASSES[kind])
    return t
