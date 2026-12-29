# SPDX-License-Identifier: MIT
"""Manos y pies con estructura de ZSpheres."""
import numpy as np

from ..anatomy.labels import FRONT

# Una esfera por articulación: muñeca, un hueso de palma por dedo, nudillo, dos
# articulaciones y yema. (lado, atrás, inicio) del nudillo, largo del dedo,
# grosor y cuánto se cierra, en medias palmas
RAYS = ((-.70, .05, 1.92, 1.86, .235, .08), (-.235, .12, 2.02, 2.10, .248, .16),
        (.225, .08, 1.95, 1.94, .238, .25), (.640, -.04, 1.74, 1.54, .205, .34))


def hand_figure(t, wrist, w, curl=1.0, slim=1.0):
    """Mano con la estructura habitual de ZSpheres: cada falange es el tramo
    entre dos esferas y el pulgar nace de una bola grande en la palma. w es la mitad
    del ancho de la palma."""
    down = t.direction(wrist)
    down = down / np.linalg.norm(down)
    back = np.array([0.0, 1, 0]) - down * down[1]
    back /= np.linalg.norm(back)
    c = t.C[wrist].copy()
    palm = np.cross(back, down)
    if palm[0] * c[0] > 0:
        palm = -palm

    def at(d, b, i):
        return c + (down * d + back * b + palm * i) * w

    def add(p, d, b, i, r, shape=(1, 1, 1)):
        return t.add(p, at(d, b, i), r * w, True, shape, None, 'hand')
    first = len(t)
    carpus = add(wrist, .55, .02, .02, .68, (.70, 1.06, 1.05))
    for n, (b, up, d, length, r, a) in enumerate(RAYS):
        r *= slim
        # hueso de la palma: ancho para que la mano no se abra, y algo arqueado
        k = add(carpus, .55 + (d - .55) * .52, b * .80, .04 - up * .6, .43, (.92, 1.0, 1.35))
        k = add(k, d, b, -up, r * 1.14, (1, 1.04, 1))            # nudillo
        i = -up
        for part, bend, size in ((.46, .24 + a * .8, 1.0), (.30, .16 + a * .5, .90), (.24, 0, .74)):
            step = length * part
            d += step * np.cos(a * curl)
            i += step * np.sin(a * curl)
            b += step * .07 * (b if n else -.75)
            k = add(k, d, b, i, r * size)
            a += bend
    # pulgar: su base es la bola grande de la palma
    k = add(carpus, .84, -.50, .22, .47, (.92, .96, 1.18))
    for d, b, i, r in ((1.42, -1.00, .34, .345), (2.00, -1.32, .46, .290), (2.52, -1.46, .58, .215)):
        k = add(k, d, b, i, r * slim)
    t.add_volume(carpus, at(1.04, .50, .17), .37 * w, True, 1, (.80, .85, 1.45), None,
                 "Canto de la mano")
    return first


# Pie en cuña, medido desde la bola del dedo gordo a ras de suelo:
# (afuera, atrás, arriba), semiejes
FOOT = dict(
    ankle=(.0080, .0720, .0595),
    instep=((.0085, .0530, .0375), (.0148, .0205, .0190)),
    heel=((.0080, .0800, .0215), (.0160, .0180, .0213)),
    inner=((.0035, .0270, .0235), (.0150, .0200, .0150)),       # lado del dedo gordo
    ball=((0, 0, .0135), (.0150, .0160, .0132)),
    edge=((.0170, .0420, .0145), (.0125, .0230, .0138)),        # borde exterior
    outer=((.0235, .0080, .0115), (.0130, .0160, .0112)))


TOES = (    # nace de, base, articulación y punta: (afuera, atrás, grosor)
    ('ball', (-.0010, -.0190, .0098), (-.0010, -.0300, .0086), (.0002, -.0400, .0084)),
    ('ball', (.0105, -.0170, .0078), (.0112, -.0290, .0066), (.0120, -.0395, .0062)),
    ('outer', (.0190, -.0130, .0072), (.0205, -.0245, .0061), (.0212, -.0340, .0057)),
    ('outer', (.0268, -.0075, .0068), (.0288, -.0180, .0057), (.0294, -.0268, .0053)),
    ('outer', (.0335, .0000, .0064), (.0360, -.0090, .0054), (.0364, -.0170, .0050)))


BIG_TOE_LIFT = (1.05, 1.15, 1.0)


TOE_LIFT = (1.05, 1.45, 1.0)        # la articulación sube y la yema apoya


SMOOTH_TOES = (('ball', (.0050, -.0150, .0125), (.0085, -.0330, .0088)),
               ('outer', (.0205, -.0060, .0112), (.0170, -.0230, .0088)))


def foot_figure(t, ankle, s, pitch=0.0, toes=True):
    """Pie en cuña: talón, empeine, lado del dedo gordo, borde exterior y cinco
    dedos doblados. `pitch` lo pone de puntillas sin girar los dedos. Sin `toes`,
    acaba en una punta lisa."""
    ca, sa = np.cos(pitch), np.sin(pitch)
    side = 1.0 if t.C[ankle][0] >= 0 else -1.0
    q = np.array([np.cos(pitch / 2), np.sin(pitch / 2), 0, 0])
    axis = FOOT['ball'][0][2]

    def turn(p):
        x, y, z = p
        return np.array([x * side, y * ca - (z - axis) * sa, y * sa + (z - axis) * ca + axis]) * s
    floor = t.C[ankle] - turn(FOOT['ankle'])

    def add(p, key):
        co, ax = FOOT[key]
        r = float(np.cbrt(np.prod(ax)))
        flat = key in ('ball', 'outer')
        co = np.array(co) * (side, 1, 1) * s if flat else turn(co)
        return t.add(p, floor + co, r * s, True, np.array(ax) / r, FRONT if flat else q, 'foot')
    first = len(t)
    instep = add(ankle, 'instep')
    heel = add(instep, 'heel')
    base = {'ball': add(add(instep, 'inner'), 'ball')}
    base['outer'] = add(add(heel, 'edge'), 'outer')
    for n, (origin, *rows) in enumerate(TOES if toes else SMOOTH_TOES):
        k = base[origin]
        for (x, y, r), lift in zip(rows, TOE_LIFT if n else BIG_TOE_LIFT):
            k = t.add(k, floor + np.array([x * side, y, r * lift]) * s, r * s, True,
                      (1, 1.05, .92) if toes else (1.45, 1.2, .82), FRONT, 'foot')
    if not toes:
        return first
    for co, name in (((.0175, .0710, .0500), "Tobillo externo"),
                     ((-.0005, .0660, .0535), "Tobillo interno")):
        t.add_volume(instep, floor + turn(co), .0066 * s, True, 1, (.8, 1, 1.2), q, name)
    return first
