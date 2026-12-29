# SPDX-License-Identifier: MIT
"""Personajes estilizados: especie más forma de cuerpo."""
import numpy as np

from ..anatomy.labels import FRONT
from ..core.rotation import qarc
from ..core.tree import Tree

# Medidas con la altura hasta el cuello como referencia.
# torso: (y, z, radio, forma) de abajo arriba; la primera es la raíz.
# arm/leg: grosores en músculo, articulación, músculo, muñeca o tobillo.
BODIES = {
    'PEAR': ("Pera", "Barriga enorme, hombros pequeños: bonachón", dict(
        torso=((.01, .37, .172, (1.10, 1, .92)), (-.02, .485, .180, (1.08, 1.02, 1)),
               (.01, .665, .122, (1.20, .95, .88))),
        neck=(0, .765, .070), head=.150, shoulder=(.128, .01, .695, .058), hip=(.092, .012, .285, .100),
        arm=(.19, .175, .062, .042, .064, .036), leg=(.088, .054, .064, .040), hand=1.0, foot=1.0)),
    'WEDGE': ("Cuña", "Pecho y antebrazos gigantes, piernas mínimas: forzudo", dict(
        torso=((.015, .385, .080, (1.18, 1, .90)), (.0, .475, .092, (1.15, .95, 1)),
               (-.01, .665, .182, (1.28, .86, .95))),
        neck=(-.02, .800, .075), head=.112, shoulder=(.222, .0, .715, .086), hip=(.060, .012, .335, .064),
        arm=(.205, .205, .080, .050, .092, .046), leg=(.064, .036, .048, .028), hand=1.25, foot=.95)),
    'BEAN': ("Judía", "Esbelto y curvado, extremidades largas: ágil", dict(
        torso=((.022, .455, .086, (1.12, 1.02, .95)), (-.006, .555, .062, (1.10, .95, 1)),
               (.008, .675, .083, (1.16, .92, 1.10))),
        neck=(-.004, .775, .034), head=.138, shoulder=(.092, .012, .718, .034), hip=(.056, .018, .410, .060),
        arm=(.175, .170, .034, .023, .037, .019), leg=(.058, .032, .042, .021), hand=1.35, foot=1.1)),
    'BALL': ("Bola", "Todo cuerpo, patitas finas: cómico", dict(
        torso=((.0, .445, .225, (1.05, 1, .98)), (-.005, .590, .180, (1.06, .98, 1))),
        neck=(-.01, .735, .095), head=.130, shoulder=(.185, .0, .610, .042), hip=(.098, .005, .275, .056),
        arm=(.165, .150, .036, .027, .042, .024), leg=(.046, .031, .042, .025), hand=1.3, foot=1.25)),
    'DROP': ("Gota", "Hombros estrechos y caderas anchas: dulce o coqueto", dict(
        torso=((.015, .355, .135, (1.14, 1.02, .95)), (.0, .480, .105, (1.10, .98, 1.1)),
               (.005, .640, .074, (1.14, .92, 1.05))),
        neck=(-.002, .735, .036), head=.152, shoulder=(.080, .012, .678, .034), hip=(.074, .012, .275, .080),
        arm=(.165, .155, .035, .025, .041, .022), leg=(.070, .042, .050, .028), hand=1.2, foot=1.0)),
    'BRICK': ("Bloque", "Ancho de arriba abajo, sin cintura: tozudo", dict(
        torso=((.01, .375, .132, (1.24, 1, .90)), (.0, .510, .142, (1.22, .95, 1)),
               (.0, .670, .148, (1.26, .92, .92))),
        neck=(-.01, .790, .085), head=.122, shoulder=(.182, .0, .708, .072), hip=(.086, .005, .310, .080),
        arm=(.18, .170, .068, .050, .076, .044), leg=(.074, .054, .066, .042), hand=1.05, foot=1.05)),
}


# Cabezas en radios del cráneo, mirando a -Y. Cadenas de (x, y, z, r, forma);
# x > 0 se refleja. `bits`: (nombre, x, y, z, r, forma, tipo) con tipo 1 suma,
# -1 hunde y 2 pieza aparte.
EYES = lambda x, y, z, r: (("Cuenca", x, y - .02, z, r * 1.35, (1.1, .7, 1), -1),
                           ("Ojo", x, y + .06, z, r, (1, 1, 1), 2))


SPECIES = {
    'BEAR': ("Oso", dict(
        skull=(1.0, (1.08, .94, .96)), body='PEAR', scale=1.05, tail='STUB', feet='PAW',
        chains=(((0, -.80, -.30, .50, (1.05, .95, .84)),),),
        ears=(((.74, .08, .74, .31, (1, .50, 1)),),),
        bits=(("Moflete", .58, -.42, -.38, .46, (1, .9, .9), 1),
              ("Ceja", .36, -.78, .36, .24, (1.4, .7, .6), 1),
              ("Nariz", 0, -1.27, -.08, .18, (1.35, .8, .85), 2), *EYES(.37, -.86, .10, .13)))),
    'RABBIT': ("Conejo", dict(
        skull=(.92, (.96, 1.0, 1.0)), body='BEAN', scale=1.0, tail='PUFF', feet='LONG',
        chains=(((0, -.62, -.30, .50, (1.10, .85, .80)),),),
        ears=(((.36, .12, .78, .17, (1, .7, 1)), (.56, .24, 1.55, .27, (1, .36, 1.35)),
               (.70, .30, 2.35, .11, (1, .5, 1))),),
        bits=(("Moflete", .42, -.62, -.42, .36, (1, .9, .85), 1),
              ("Nariz", 0, -1.06, -.10, .11, (1.4, .8, .8), 2),
              ("Diente", .075, -.98, -.66, .085, (.9, .5, 1.5), 2), *EYES(.50, -.70, .20, .17)))),
    'FOX': ("Zorro", dict(
        skull=(.92, (1.12, .94, .90)), body='BEAN', scale=1.08, tail='BUSHY', feet='PAW',
        chains=(((0, -.72, -.22, .40, (1.05, 1, .85)), (0, -1.45, -.34, .17, (1, 1, .9))),),
        ears=(((.52, .06, .62, .36, (.95, .46, 1)), (.78, .10, 1.42, .06, (1, .7, 1))),),
        bits=(("Moflete", .72, -.22, -.36, .40, (.95, .9, .85), 1),
              ("Nariz", 0, -1.66, -.28, .11, (1.2, .9, .9), 2), *EYES(.42, -.78, .16, .14)))),
    'CAT': ("Gato", dict(
        skull=(1.0, (1.12, .92, .90)), body='DROP', scale=1.05, tail='LONG', feet='PAW',
        chains=(((0, -.70, -.32, .36, (1.30, .80, .74)),),),
        ears=(((.56, .06, .66, .30, (1, .44, 1)), (.76, .08, 1.18, .06, (1, .7, 1))),),
        bits=(("Moflete", .50, -.50, -.32, .36, (1, .9, .85), 1),
              ("Nariz", 0, -1.02, -.16, .09, (1.4, .8, .8), 2), *EYES(.43, -.76, .12, .19)))),
    'CROC': ("Cocodrilo", dict(
        skull=(.74, (1.12, 1.05, .84)), body='PEAR', scale=1.12, tail='THICK', feet='PAW',
        chains=(((0, -.78, .04, .46, (1.10, 1, .60)), (0, -1.55, -.02, .37, (1.05, 1, .56)),
                 (0, -2.10, .02, .33, (1.10, .9, .62))),
                ((0, -.62, -.46, .35, (1.20, 1, .52)), (0, -1.38, -.68, .29, (1.10, 1, .46)),
                 (0, -1.92, -.78, .23, (1.15, 1, .52)))),
        ears=(),
        bits=(("Párpado", .40, -.10, .56, .30, (1, 1, .9), 1), ("Ojo", .42, -.30, .60, .20, (1, 1, 1), 2),
              ("Orificio", .16, -2.18, .22, .11, (1, 1, .8), 1),
              *(("Diente", x, y, z, .075, (.8, .8, 1.5), 2) for x, y, z in (
                  (.40, -1.05, -.26), (.37, -1.50, -.28), (.33, -1.95, -.24)))), crest=True)),
    'DEER': ("Ciervo", dict(
        skull=(.80, (1.0, 1.0, 1.0)), body='WEDGE', scale=1.05, tail='STUB', feet='HOOF',
        chains=(((0, -.66, -.26, .46, (.92, 1, .92)), (0, -1.32, -.52, .32, (1.02, 1, .86))),),
        ears=(((.66, .20, .34, .17, (1, .6, 1)), (1.22, .24, .48, .22, (1.35, .40, .9)),
               (1.66, .26, .50, .06, (1, .6, 1))),),
        horns=(((.30, .06, .72, .14), (.62, .22, 1.36, .10), (.98, .16, 1.92, .085), (.92, -.04, 2.46, .035)),
               ((.62, .22, 1.36, .09), (.46, -.18, 1.80, .035)), ((.98, .16, 1.92, .08), (1.36, .16, 2.26, .03))),
        bits=(("Nariz", 0, -1.60, -.42, .17, (1.25, .8, .85), 2), *EYES(.52, -.50, .10, .14)))),
    'MONKEY': ("Mono", dict(
        skull=(.98, (1.0, .98, 1.0)), body='WEDGE', scale=1.22, tail='CURL', feet='PAW',
        chains=(((0, -.62, -.48, .54, (1.16, .85, .82)),),),
        ears=(((1.0, .10, -.02, .32, (.42, 1, 1.1)),),),
        bits=(("Ceja", .32, -.80, .28, .28, (1.4, .7, .6), 1),
              ("Nariz", .10, -1.07, -.22, .09, (1.1, .8, .8), 2), *EYES(.33, -.86, .02, .14)))),
    'BIRD': ("Pájaro", dict(
        skull=(.92, (.98, 1.0, 1.0)), body='BALL', scale=1.10, tail='FAN', feet='BIRD', wings=True,
        chains=(((0, -.70, -.10, .33, (1.10, 1, .90)), (0, -1.45, -.32, .05, (1, 1, 1))),),
        ears=(((0, .05, .86, .16, (.6, 1, 1)), (0, .32, 1.34, .05, (1, 1, 1))),),
        bits=EYES(.48, -.66, .22, .20))),
    'FROG': ("Rana", dict(
        skull=(1.0, (1.36, 1.02, .74)), body='BALL', scale=1.15, tail=None, feet='LONG',
        chains=(((0, -.52, -.18, .66, (1.45, .85, .62)),),), ears=(),
        bits=(("Párpado", .66, -.14, .84, .40, (1, 1, .95), 1), ("Ojo", .72, -.40, .92, .27, (1, 1, 1), 2)))),
    'HUMAN': ("Persona", dict(
        skull=(1.0, (.94, 1.02, 1.0)), body='BEAN', scale=1.08, tail=None, feet='SHOE',
        chains=(((0, -.22, -.66, .58, (1.02, 1.0, .88)),),),
        ears=(((.92, .10, -.28, .20, (.45, 1, 1.25)),),),
        bits=(("Nariz", 0, -1.06, -.36, .14, (.9, 1.1, 1.1), 2),
              ("Ceja", .36, -.90, .14, .12, (1.9, .7, .6), 1), *EYES(.35, -.90, -.10, .12)))),
}


TAILS = {       # en radios de pelvis, desde la espalda: (y, z, r)
    'STUB': ((1.05, .10, .26),),
    'PUFF': ((1.10, .15, .42),),
    'BUSHY': ((1.0, -.05, .20), (1.75, -.10, .42), (2.65, .55, .60), (3.05, 1.55, .40), (2.95, 2.25, .06)),
    'LONG': ((1.0, .0, .17), (1.8, -.25, .14), (2.7, .15, .13), (3.05, 1.15, .13), (2.75, 2.0, .12), (3.0, 2.6, .10)),
    'CURL': ((1.0, .0, .20), (2.0, -.35, .16), (3.1, .15, .15), (3.55, 1.35, .14), (3.0, 2.35, .13),
             (2.15, 2.35, .12), (1.95, 1.70, .11), (2.45, 1.45, .10)),
    'THICK': ((.80, -.22, .62), (1.65, -.95, .50), (2.60, -1.45, .36), (3.45, -1.20, .24), (4.05, -.55, .10)),
    'FAN': ((1.0, .05, .22), (1.55, .20, .30)),
}


def _limb(t, start, tag, dirs, lens, r, tips):
    """Músculo, articulación, músculo y remate. Devuelve el último índice."""
    (up, low), (la, lb) = dirs, lens
    up, low = (np.array(d, float) / np.linalg.norm(d) for d in (up, low))
    c = t.C[start]
    joint = c + up * la
    i = t.add(start, c + up * la * .42, r[0], True, (.95, 1.05, 1.12), None, tag)
    i = t.add(i, joint, r[1], True, tag=tag)
    i = t.add(i, joint + low * lb * .34, r[2], True, (.96, 1.05, 1.15), None, tag)
    return t.add(i, joint + low * lb, r[3], True, tag=tips)


def character(species='BEAR', shape='AUTO', exaggeration=1.0, head=1.0, hands='AUTO'):
    """Árbol del personaje, con la altura del cuerpo cercana a 1."""
    sp = SPECIES[species][1]
    b = BODIES[sp['body'] if shape == 'AUTO' else shape][2]
    radii = [x[2] for x in b['torso']] + list(b['arm'][2:]) + list(b['leg'])
    mean = float(np.exp(np.mean(np.log(radii))))

    def ex(r):                  # exagerar = separar los grosores de su media
        return mean * (r / mean) ** exaggeration
    t = Tree()
    y, z, r, s = b['torso'][0]
    k = t._append((0, y, z), ex(r), -1, 0, s, FRONT, 'torso')
    pelvis = k
    for y, z, r, s in b['torso'][1:]:
        k = t.add(k, (0, y, z), ex(r), True, s, FRONT, 'torso')
    chest = k
    y, z, r = b['neck']
    neck = t.add(chest, (0, y, z), r, True, tag='neck')

    # cabeza
    u = b['head'] * sp['scale'] * head
    size, form = sp['skull']
    c = np.array([0, y - .10 * u, z + size * form[2] * u * .86])
    skull = t.add(neck, c, size * u, True, form, FRONT, 'head')
    for tag, chains in (('head', sp['chains']), ('ear', sp['ears']), ('horn', sp.get('horns', ()))):
        for chain in chains:
            k = skull
            for row in chain:
                p = c + np.array(row[:3]) * u
                if tag == 'horn' and k == skull and row is not sp['horns'][0][0]:
                    # las puntas salen del asta principal
                    k = int(np.argmin(np.linalg.norm(t.C - p, axis=1)))
                    continue
                k = t.add(k, p, row[3] * u, True, row[4] if len(row) > 4 else (1, 1, 1), FRONT, tag)
    for name, x, y0, z0, r, s, kind in sp['bits']:
        t.add_volume(skull, c + np.array([x, y0, z0]) * u, r * u, True, kind, s, FRONT, name)

    # brazos o alas
    x, y, z, r = b['shoulder']
    sh = t.add(chest, (x, y, z), ex(r), True, tag='shoulder')
    la, lb, *ar = b['arm']
    if sp.get('wings'):
        k = sh
        unit = (la + lb) * .72
        for d, r in (((.42, .02, -.26), .62), ((.86, .04, -.50), .56), ((1.22, .08, -.92), .48)):
            k = t.add(k, (x, y, z) + np.array(d) * unit, ar[2] * r, True, tag='wing')
            for back in (.10, .42):     # dos plumas por esfera, abiertas hacia atrás
                tip = np.array(d) + (.10 - back * .2, back, -.72 + back * .5)
                mid = np.array(d) * .5 + tip * .5
                f = t.add(k, (x, y, z) + mid * unit, ar[2] * r * .86, True, tag='wing')
                t.add(f, (x, y, z) + tip * unit, ar[2] * r * .45, True, tag='wing')
    else:
        wrist = _limb(t, sh, 'arm', ((.60, .04, -.80), (.42, -.26, -.87)), (la, lb),
                      [ex(r) for r in ar], 'arm')
        _hand(t, wrist, .049 * b['hand'], {'0': 0, '5': 4}.get(hands, 3))

    # piernas y pies
    x, y, z, r = b['hip']
    hip = t.add(pelvis, (x, y, z), ex(r), True, tag='hip')
    lr = [ex(r) for r in b['leg']]
    knee = np.array([x * 1.12, y - .018, z * .50])
    ankle = np.array([x * 1.18, y + .022, .042 * b['foot'] + .012])
    k = t.add(hip, (np.array([x, y, z]) * .55 + knee * .45), lr[0], True, (.95, 1.06, 1.1), None, 'leg')
    k = t.add(k, knee, lr[1], True, tag='leg')
    k = t.add(k, knee * .62 + ankle * .38 + (0, .012, 0), lr[2], True, (.96, 1.05, 1.15), None, 'leg')
    k = t.add(k, ankle, lr[3], True, tag='foot')
    _foot(t, k, ankle, max(lr[3], .026), b['foot'], sp['feet'])

    # cola y cresta
    pr, pc = t.R[pelvis] * t.S[pelvis][1], t.C[pelvis]
    f = min(pr, .125) / .125 * .125
    k = pelvis
    base = pc + (0, pr - f, 0)
    for n, (y, z, r) in enumerate(TAILS.get(sp['tail'], ())):
        s = (2.2, 1, .28) if sp['tail'] == 'FAN' and n else (1, 1, 1)
        k = t.add(k, base + np.array([0, y, z]) * f, r * f, True, s,
                  FRONT if sp['tail'] == 'FAN' else None, 'tail')
    if sp.get('crest'):
        _crest(t, [skull, neck, chest, pelvis] + [i for i in range(len(t)) if t.T[i] == 'tail'])
    # las tablas usan formas alargadas; la figura sale siempre hecha de esferas
    t = t.rounded(whole=('arm', 'leg', 'hand', 'foot'))
    t.C[:, 2] -= t.bounds()[0][2]
    return t


def _hand(t, wrist, w, fingers, curl=0.0):
    """Palma con volumen y dedos gordos; w es la mitad del ancho."""
    down = t.direction(wrist)
    down = down / np.linalg.norm(down)
    back = np.array([0.0, 1, 0]) - down * down[1]
    back /= np.linalg.norm(back)
    c = t.C[wrist]

    inward = np.cross(back, down)
    if inward[0] * c[0] > 0:
        inward = -inward

    def at(d, b, c_=0.0):       # los dedos se cierran hacia la palma
        return c + down * d * w + back * b * w + inward * c_ * w
    palm = t.add(wrist, at(1.15, 0), w, True, (.66, 1.06, 1.02), None, 'hand')
    if fingers == 0:
        k = t.add(palm, at(2.15, .05), w * .86, True, (.62, 1.05, 1), None, 'hand')
        t.add(k, at(2.85, .02), w * .62, True, (.70, 1.1, 1), None, 'hand')
    rows = {3: ((-.66, .37, 1.55), (0, .40, 1.75), (.64, .35, 1.45)),
            4: ((-.78, .29, 1.55), (-.26, .31, 1.78), (.27, .30, 1.70), (.76, .26, 1.35))}
    for b, r, n in rows.get(fingers, ()):
        k = t.add(palm, at(1.95, b), r * w, True, tag='hand')
        k = t.add(k, at(1.95 + n * .5, b * 1.18, curl * .5), r * w * .96, True, tag='hand')
        t.add(k, at(1.95 + n * (1 - curl * .25), b * 1.22, curl * 2.1), r * w * .84, True, tag='hand')
    k = t.add(palm, at(1.05, -.98), .40 * w, True, tag='hand')
    t.add(k, at(1.75, -1.52), .35 * w, True, tag='hand')


def _foot(t, k, a, r, f, kind):
    x, y = a[0], a[1]
    L = {'LONG': .185, 'SHOE': .125, 'PAW': .110, 'HOOF': .060, 'BIRD': .120}[kind] * f
    if kind == 'BIRD':
        for dx, dy in ((0, -1), (.52, -.82), (-.52, -.82), (0, .62)):
            m = t.add(k, (x + dx * L * .5, y + dy * L * .5, .018), .0165 * f, True, tag='foot')
            t.add(m, (x + dx * L, y + dy * L, .012), .0105 * f, True, tag='foot')
        return
    if kind == 'HOOF':
        t.add(k, (x, y - .018, .026 * f), r * 1.18, True, (1, 1.18, .82), FRONT, 'foot')
        return
    w = {'LONG': .036, 'SHOE': .036, 'PAW': .044}[kind] * f
    t.add(k, (x, y + .022 * f, .030 * f), r * .95, True, (1, 1, .9), FRONT, 'foot')
    arch = t.add(k, (x * 1.02, y - L * .34, .036 * f), w * .92, True, (1, 1.15, .88), FRONT, 'foot')
    ball = t.add(arch, (x * 1.08, y - L * .80, .028 * f), w, True, (1.08, 1.05, .70), FRONT, 'foot')
    if kind != 'SHOE':
        for d in (-.62, 0, .62):
            t.add_volume(ball, (x * 1.08 + d * w, y - L * .80 - w * (.95 - abs(d) * .25), .021 * f),
                         w * .44, True, 1, (1, 1.15, .9), FRONT, "Dedo")


def _crest(t, line):
    """Placas a lo largo de la espalda, apoyadas en la superficie."""
    for a, b in zip(line, line[1:]):
        L = np.linalg.norm(t.C[b] - t.C[a])
        n = max(int(round(L / .062)), 1)
        for j in range(n):
            u = (j + .5) / n
            c = t.C[a] * (1 - u) + t.C[b] * u
            d = t.C[b] - t.C[a]
            out = np.cross((1, 0, 0), d / max(np.linalg.norm(d), 1e-9))
            if out[1] < 0 and abs(out[1]) > abs(out[2]) or abs(out[1]) <= abs(out[2]) and out[2] < 0:
                out = -out
            r = (t.R[a] * t.S[a][1]) * (1 - u) + (t.R[b] * t.S[b][1]) * u
            h = float(np.clip(r * .22, .010, .021))
            q = qarc(np.array([0.0, 0, 1]), out)
            t.add_volume(b, c + out * (r + h * .35), h, True, 2, (.55, .95, 1.5), q, "Placa")


def random_choice(rng):
    """Combinación al azar que se sale de la forma habitual de la especie."""
    sp = rng.choice(list(SPECIES))
    shapes = list(BODIES)
    return dict(species=sp, shape=rng.choice(shapes),
                exaggeration=round(rng.uniform(.9, 1.35), 2), head=round(rng.uniform(.85, 1.35), 2))
