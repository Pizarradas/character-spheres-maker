# SPDX-License-Identifier: GPL-3.0-or-later
"""Piezas incluidas: manos, pies, cabezas, orejas..."""
from ..anatomy.attach import extract
from ..anatomy.labels import FRONT
from .humanoid import humanoid
from .mannequins import mannequin


def loose_piece(tag, rows, pairs):
    """Pieza definida a mano: (x, y, z, r, padre[, forma]) en radios del padre."""
    t = dict(kind='part', tag=tag, upright=True, C=[], R=[], P=[], M=[], S=[], Q=[], T=[])
    n = len(rows)
    for side in ((1, -1) if pairs else (1,)):
        base = 0 if side == 1 else n
        for k, row in enumerate(rows):
            x, y, z, r, p = row[:5]
            t['C'].append([x * side, y, z])
            t['R'].append(r)
            t['P'].append(p + base if p >= 0 else -1)
            t['M'].append((k + n if side == 1 else k) if pairs else k)
            t['S'].append(list(row[5]) if len(row) > 5 else [1, 1, 1])
            t['Q'].append(list(FRONT))
            t['T'].append(tag)
    return t


def builtin():
    out = {}
    for n, key, name in ((4, 'hand5', "Mano de 5 dedos"), (3, 'hand4', "Mano de 4 dedos (cartoon)"),
                         (0, 'mitten', "Manopla")):
        t = humanoid(n)
        out[key] = (name, extract(t, t.T.index('hand')))
    t = humanoid()
    out['foot'] = ("Pie", extract(t, t.T.index('foot')))
    for kind, hand, foot in (('HEROINE', 'hand_thin', 'foot_tip'), ('HERO', 'hand_wide', 'foot_flat')):
        t = mannequin(kind)
        out[hand] = ("Mano articulada", extract(t, t.T.index('hand')))
        out[foot] = ("Pie con dedos", extract(t, t.T.index('foot')))
    t = humanoid()
    out['head'] = ("Cabeza", extract(t, t.T.index('head')))
    out['ears'] = ("Orejas", loose_piece('ear', [
        (.92, .05, -.12, .13, -1, (.6, 1, 1)), (1.06, .10, .06, .17, 0, (.4, 1, 1.25))], True))
    out['cat'] = ("Orejas de gato", loose_piece('ear', [
        (.52, .0, .72, .24, -1, (1.1, .6, 1)), (.68, .02, 1.22, .05, 0)], True))
    out['horns'] = ("Cuernos", loose_piece('horn', [
        (.50, -.25, .74, .17, -1), (.86, -.30, 1.08, .13, 0), (.92, -.38, 1.50, .035, 1)], True))
    out['tail'] = ("Cola", loose_piece('tail', [
        (0, .85, -.10, .36, -1), (0, 1.75, -.70, .28, 0), (0, 2.55, -1.15, .22, 1),
        (0, 3.45, -.95, .17, 2), (0, 4.10, -.30, .08, 3)], False))
    return out
