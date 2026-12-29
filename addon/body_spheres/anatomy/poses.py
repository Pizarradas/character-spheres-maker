# SPDX-License-Identifier: GPL-3.0-or-later
"""Posturas predefinidas."""
import numpy as np

from ..core.rotation import FLIP, qarc, qmat
from .skeleton import mid_joint, part_runs

# Direcciones (afuera, atrás, arriba) de cada mitad de brazos y piernas. Al ser
# absolutas, aplicar una pose dos veces da lo mismo que aplicarla una.
POSES = {
    'A': ("Pose A", "Neutra, para esculpir y poner huesos", dict(
        arm=((.40, .02, -.92), (.38, -.27, -.88)), leg=((.08, -.10, -.99), (.02, .12, -.99)),
        spine=(0, 0), head=0)),
    'RELAX': ("Relajada", "Brazos sueltos y codos algo doblados: se lee más natural", dict(
        arm=((.20, .05, -.98), (.10, -.36, -.93)), leg=((.07, -.10, -.99), (.02, .12, -.99)),
        spine=(0, 0), head=0)),
    'CONTRA': ("Contrapposto", "Peso en una pierna; caderas y hombros en sentidos opuestos", dict(
        arm=((.18, .06, -.98), (.10, -.40, -.91)), leg=((-.09, -.08, -1), (-.06, .11, -.99)),
        arm2=((.26, .02, -.96), (.02, -.62, -.78)), leg2=((.20, -.24, -.95), (.08, .20, -.97)),
        spine=(-.12, .24), head=-.07)),
    'WAVE': ("Saludo", "Un brazo en alto y el peso en una pierna", dict(
        arm=((.80, -.05, .55), (.30, -.10, .95)), leg=((-.05, -.08, -1), (-.04, .11, -.99)),
        arm2=((.42, .10, -.90), (-.05, -.55, -.83)), leg2=((.20, -.24, -.95), (.08, .20, -.97)),
        spine=(-.09, .20), head=.10)),
    'GUARD': ("En guardia", "Piernas abiertas y puños delante", dict(
        arm=((.50, -.45, -.74), (-.15, -.75, .64)), leg=((.42, -.42, -.80), (.10, .28, -.95)),
        arm2=((.62, -.05, -.78), (-.10, -.88, .46)), leg2=((.50, .30, -.81), (.16, .42, -.89)),
        spine=(0, 0), head=0)),
    'RUN': ("Carrera", "Zancada larga con brazos opuestos", dict(
        arm=((.32, .70, -.64), (.12, -.55, -.83)), leg=((.08, -.80, -.60), (.04, .25, -.97)),
        arm2=((.32, -.62, -.72), (-.05, -.70, .71)), leg2=((.08, .55, -.83), (.04, .92, -.38)),
        spine=(0, 0), head=0, lift=True)),
}


def _aim(t, i, d):
    """Orienta el tramo que llega a i sin cambiar su longitud."""
    old = t.direction(i)
    if np.linalg.norm(old) < 1e-9:
        return
    d = np.asarray(d, float)
    q = qarc(old, d)
    if q[0] < 1 - 1e-12:
        t.rotate(i, q[1:], 2 * np.arccos(np.clip(q[0], -1, 1)), False)


def _straighten(t):
    """Endereza el tronco en la vista frontal."""
    for i in t.order():
        if t.P[i] >= 0 and t.is_central(i) and not t.V[i]:
            d = t.direction(i)
            if abs(d[0]) > 1e-7:
                _aim(t, i, (0, d[1], np.hypot(d[0], d[2]) * np.sign(d[2] or 1)))


def pose(t, name):
    """Aplica una pose a una figura con brazos y piernas. Devuelve si pudo."""
    p = POSES[name][2]
    arms, legs = part_runs(t, 'arm'), part_runs(t, 'leg')
    if not arms or len(legs) != 2:
        return False
    floor = t.bounds()[0][2]
    # el tronco vuelve a su sitio antes de repartir ángulos
    _straighten(t)
    pelvis = next((i for i in range(len(t)) if t.P[i] < 0), 0)
    hips = [i for i in t.links_from(pelvis) if t.T[i] == 'hip']
    right = lambda i: t.pair(i) >= 0 and i > t.pair(i)
    for run in part_runs(t, 'hip') + part_runs(t, 'shoulder'):
        j = run[-1]
        k = t.pair(j)
        if k >= 0 and j < k:
            for a in run[1:]:
                b = t.pair(a)
                d = (t.direction(a) + t.direction(b) * FLIP) / 2
                _aim(t, a, d)
                _aim(t, b, d * FLIP)
    lean, shoulders = p['spine']
    if lean:
        for h in hips:              # la pelvis bascula: sube el lado que carga
            t.rotate(h, (0, 1, 0), lean, False)
        spine = [i for i in part_runs(t, 'torso')[0] if t.P[i] >= 0]
        n = max(len(spine), 1)
        for k, i in enumerate(spine):   # la columna compensa en C
            t.rotate(i, (0, 1, 0), lean * .6 if k == 0 else shoulders / n, False)
        for i in range(len(t)):
            if t.T[i] == 'neck' and not t.V[i] and t.T[t.P[i]] != 'neck':
                t.rotate(i, (0, 1, 0), p['head'], False)
    soles = []
    for runs, key in ((arms, 'arm'), (legs, 'leg')):
        for run in runs:
            second = right(run[-1])
            up, down = p.get(key + '2', p[key]) if second else p[key]
            side = FLIP if second else np.ones(3)
            L = [np.linalg.norm(t.direction(i)) for i in run[1:]]
            half = mid_joint(t, run)
            s = 0
            for i, l in zip(run[1:], L):
                d = up if (s + l / 2) / sum(L) < half else down
                _aim(t, i, np.array(d, float) * side)
                s += l
            feet = [i for i in t.links_from(run[-1]) if t.T[i] == 'foot']
            for i in feet if key == 'leg' else ():      # pies planos al suelo
                if p.get('lift') and second:
                    continue        # el pie de atrás va en el aire
                _flat_foot(t, i, side)
                soles.append((t.bounds(t.branch(i))[0][2], second, run, i, side, half, L))
    if 'leg2' in p and len(soles) == 2:
        _plant(t, p['leg2'], *sorted(soles, key=lambda x: x[1]))
    t.C[:, 2] += floor - t.bounds()[0][2]
    return True


def _plant(t, dirs, fixed, free):
    """Dobla más o menos la pierna libre hasta que su pie toca el suelo."""
    _, _, run, ankle, side, half, L = free
    lo, hi = 0.0, 3.0
    for _ in range(18):
        w = (lo + hi) / 2
        s = 0
        for i, l in zip(run[1:], L):
            d = np.array(dirs[0] if (s + l / 2) / sum(L) < half else dirs[1], float)
            d[1] *= w
            _aim(t, i, d * side)
            s += l
        _flat_foot(t, ankle, side)
        if t.bounds(t.branch(ankle))[0][2] < fixed[0]:
            lo = w
        else:
            hi = w


def _plant_toes(t, foot, side):
    """Pie con dedos: gira entero desde el tobillo hasta que los dedos apoyan,
    así uno de puntillas sigue de puntillas."""
    tip = max(t.branch(foot), key=lambda i: np.linalg.norm(t.C[i] - t.C[foot]) * (t.V[i] == 0))
    for goal in ('up', 'front'):
        m = qmat(t.Q[tip])
        if goal == 'up':
            q = qarc(m[:, 2], np.array([0.0, 0, 1]))
        else:
            now = np.arctan2(-m[0, 1] * side[0], m[1, 1])
            q = np.array([np.cos((.14 - now) / 2), 0, 0, np.sin((.14 - now) / 2) * side[0]])
        if abs(q[0]) < 1 - 1e-12:
            t.rotate(foot, q[1:], 2 * np.arctan2(np.linalg.norm(q[1:]), q[0]), False)


def _flat_foot(t, ankle, side):
    ends = [i for i in t.branch(ankle) if not t.V[i] and not t.links_from(i)]
    if len(ends) >= 5:
        return _plant_toes(t, ankle, side)
    _aim(t, ankle, (0, 0, -1))
    toes = [i for i in t.links_from(ankle)]
    if not toes:
        return
    tip = max(t.branch(ankle), key=lambda i: np.linalg.norm(t.C[i] - t.C[ankle]))
    d = t.C[tip] - t.C[ankle]
    yaw = np.arctan2(d[0] * side[0], -d[1]) - .14
    for i in toes:
        t.rotate(i, (0, 0, 1), -yaw * side[0], False)
    # suela horizontal: talón y punta a la misma altura
    lows = []
    for i in t.branch(ankle):
        e = np.linalg.norm(t.shapes()[i][2])
        lows.append((t.C[i][1], t.C[i][2] - e, i))
    heel, toe = max(lows), min(lows)
    if heel[0] - toe[0] > 1e-6:
        a = np.arctan2(toe[1] - heel[1], heel[0] - toe[0])
        for i in toes:
            t.rotate(i, (1, 0, 0), a, False)
