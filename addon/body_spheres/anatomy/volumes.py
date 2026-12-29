# SPDX-License-Identifier: MIT
"""Capa de volúmenes: músculos y rostro."""
import numpy as np

from ..core.rotation import qmat
from .skeleton import mid_joint, part_runs, point_along

# nombre, parte, posición a lo largo de la parte (0-1), posición respecto a la
# superficie (afuera, atrás), tamaño respecto al grosor local, forma, signo
HUMAN_MUSCLES = (
    ("Pectoral", 'torso', .78, (.45, -.70), .54, (1.42, .44, .80), 1),
    ("Dorsal", 'torso', .60, (.66, .36), .60, (.74, .88, 1.40), 1),
    ("Trapecio", 'torso', .93, (.50, .42), .78, (1.50, .72, .90), 1),
    ("Abdomen", 'torso', .30, (.20, -.84), .30, (.85, .52, 2.3), 1),
    ("Oblicuo", 'torso', .15, (.78, -.05), .42, (.62, 1.10, 1.0), 1),
    ("Surco de la espalda", 'torso', .50, (0, 1.16), .24, (.70, .75, 4.2), -1),
    ("Línea alba", 'torso', .42, (0, -1.14), .20, (.60, .75, 4.0), -1),
    ("Glúteo", 'hip', 1, (-.06, .42), .84, (1.0, .95, 1.05), 1),
    ("Deltoides", 'arm', .08, (.36, 0), 1.02, (.88, 1.12, 1.45), 1),
    ("Bíceps", 'arm', .31, (-.05, -.56), .76, (.92, .85, 1.7), 1),
    ("Tríceps", 'arm', .27, (.10, .60), .78, (1.0, .80, 1.9), 1),
    ("Supinador", 'arm', .53, (.44, -.12), .74, (.72, .95, 1.8), 1),
    ("Flexores", 'arm', .60, (-.38, .05), .72, (.75, .95, 1.6), 1),
    ("Recto femoral", 'leg', .27, (.05, -.50), .70, (.92, .75, 2.2), 1),
    ("Vasto externo", 'leg', .30, (.44, -.22), .70, (.72, .95, 2.1), 1),
    ("Vasto interno", 'leg', .43, (-.42, -.38), .56, (.85, .90, 1.2), 1),
    ("Isquiotibiales", 'leg', .33, (0, .54), .68, (1.0, .75, 2.0), 1),
    ("Rótula", 'leg', .575, (0, -.78), .42, (.90, .62, 1.05), 1),
    # la cabeza externa del gemelo queda más alta que la interna
    ("Gemelo externo", 'leg', .70, (.36, .44), .66, (.76, .85, 1.55), 1),
    ("Gemelo interno", 'leg', .76, (-.38, .44), .70, (.78, .88, 1.50), 1),
)


OLD_NAMES = {"Antebrazo", "Cuádriceps", "Gemelo"}     # conjuntos de la 0.4


ANIMAL_MUSCLES = (
    ("Brazo y muslo", 'leg', .10, (.30, 0), .98, (.62, 1.30, 1.40), 1),
    ("Antebrazo y pierna", 'leg', .40, (.05, .40), .70, (.85, .95, 1.7), 1),
    ("Lomo", 'torso', .45, (.32, -.62), .46, (.80, .55, 1.7), 1),
)


FACE = (        # respecto al cráneo: (afuera, atrás, arriba)
    ("Cuenca", (.37, -.98, -.28), .24, (1.20, .85, .90), -1),
    ("Nariz", (0, -1.00, -.60), .16, (.72, 1.05, 1.75), 1),
    ("Pómulo", (.54, -.66, -.62), .28, (1.0, .80, .75), 1),
)


def remove_volumes(t, names=None):
    ids = [i for i in range(len(t)) if t.V[i] and (names is None or t.N[i] in names)]
    if ids:
        t._remove(ids)


# fracción del codo y la rodilla en la figura para la que se midió la tabla
TABLE_JOINT = {'arm': .522, 'leg': .5763}


def add_muscles(t, amount=1.0, table=None):
    """Musculatura básica según las partes que tenga la figura."""
    human = table is not None or 'arm' in t.T
    table = table or (HUMAN_MUSCLES if 'arm' in t.T else ANIMAL_MUSCLES if 'leg' in t.T else ())
    remove_volumes(t, {m[0] for m in table} | OLD_NAMES | {"Hombro y anca"})
    n = len(t)
    for name, tag, f, (out, back), size, shape, sign in table:
        base = f
        for run in part_runs(t, tag):
            f = base
            i = run[-1]
            central, pair = t.is_central(i), t.pair(i)
            if pair >= 0 and (t.C[i][0], i) < (t.C[pair][0], pair):
                continue        # el otro lado se crea por simetría
            if tag in TABLE_JOINT and human:
                f = min(f * mid_joint(t, run) / TABLE_JOINT[tag], 1)
            co, host, ax = point_along(t, run, f)
            m = qmat(t.Q[host])
            if central and abs(m[1, 1]) < .5 and name != "Lomo":
                continue
            side = 1.0 if central or t.C[i][0] >= 0 else -1.0
            if name == "Lomo":      # columna horizontal: el fondo es la altura
                if abs(m[2, 1]) < .5:
                    continue
                back = -back * np.sign(m[2, 1])
            co = co + m @ np.array([out * side * ax[0], back * ax[1], 0])
            r = size * amount * float(np.cbrt(ax.prod()))
            t.add_volume(host, co, r, True, sign, shape, None, name)
    return len(t) - n


def add_sockets(t):
    """Cuencas de ojos y boca en una cabeza hecha solo con esferas. Alrededor de
    cada una la malla forma bucles, que es lo que se busca para esculpir la cara."""
    find = lambda: [i for i in range(len(t)) if t.T[i] == 'head' and not t.V[i] and t.is_central(i)]
    if not find():
        return 0
    remove_volumes(t, {"Ojo", "Boca"})
    ids = find()
    n = len(t)
    skull = max(ids, key=lambda i: t.R[i])
    low = min(ids, key=lambda i: (t.C[i][2], i))
    jaw = low if low != skull else -1
    front = np.array([0.0, -1, 0])
    if jaw >= 0:                # mira hacia donde asoma la mandíbula
        axis = t.C[skull] - t.C[jaw]
        axis = axis / max(np.linalg.norm(axis), 1e-9)
        front = front - axis * (front @ axis)
        front = front / max(np.linalg.norm(front), 1e-9)
    up = np.cross([1.0, 0, 0], -front)
    up = up if up[2] > 0 else -up

    def put(i, out, high, r, name):
        d = front + np.array([out, 0, 0]) + up * high
        r = r * t.R[i]
        t.add_volume(i, t.C[i] + d / np.linalg.norm(d) * (t.R[i] - .35 * r), r, True, -1, name=name)
    snout = t.C[jaw] - t.C[skull]
    if jaw >= 0 and np.linalg.norm(snout) > t.R[jaw] + t.R[skull]:
        put(skull, .46, -.12, .22, "Ojo")
        r = .5 * t.R[jaw]           # hocico: la boca va en la punta
        d = snout / np.linalg.norm(snout)
        t.add_volume(jaw, t.C[jaw] + d * (t.R[jaw] - .35 * r), r, True, -1, name="Boca")
        return len(t) - n
    put(skull, .44, -.12, .19, "Ojo")
    # algo por debajo del centro de la mandíbula: más arriba, la malla la daría al cráneo
    if jaw >= 0:
        put(jaw, 0, -.15, .29, "Boca")
    else:
        put(skull, 0, -.78, .22, "Boca")
    return len(t) - n


def add_face(t):
    """Cuencas, nariz y pómulos orientados al frente de la cabeza."""
    remove_volumes(t, {m[0] for m in FACE})
    runs = part_runs(t, 'head')
    n = len(t)
    for run in runs[:1]:
        i = run[0] if t.T[run[0]] == 'head' else run[1]
        m = qmat(t.Q[i])
        if m[2, 2] < .6:        # solo caras verticales
            return 0
        ax = t.R[i] * t.S[i]
        for name, off, size, shape, sign in FACE:
            t.add_volume(i, t.C[i] + m @ (np.array(off) * ax), size * t.R[i], True, sign,
                         shape, t.Q[i], name)
    return len(t) - n
