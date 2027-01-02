# SPDX-License-Identifier: MIT
"""Leer y escribir piezas y figuras en JSON."""
import json

from ..core.tree import Tree


def figure_to_dict(t, props):
    return dict(kind='figure', tag='', C=t.C.tolist(), R=t.R.tolist(), P=t.P.tolist(),
                M=t.M.tolist(), S=t.S.tolist(), Q=t.Q.tolist(), T=list(t.T),
                V=t.V.tolist(), N=list(t.N), J=t.J.tolist(), F=t.F.tolist(), props=list(props))


def dict_to_figure(d):
    return Tree(d['C'], d['R'], d['P'], d['M'], d['S'], d['Q'], d['T'],
                d.get('V'), d.get('N'), d.get('J'), d.get('F'))


def read_file(path):
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    n = len(d['R'])
    if not n or any(len(d[k]) != n for k in 'CPMSQT'):
        raise ValueError("archivo de pieza no válido")
    if any(k in d and len(d[k]) != n for k in 'VNJF'):
        raise ValueError("archivo de pieza no válido")
    if any(not -1 <= p < n for k in 'PM' for p in d[k]):
        raise ValueError("archivo de pieza no válido")
    return d
