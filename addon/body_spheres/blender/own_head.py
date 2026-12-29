# SPDX-License-Identifier: GPL-3.0-or-later
"""Acoplar una cabeza propia al cuello."""
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .figure import commit, load_tree, neck_node


def neck_opening(head):
    """Centro y tamaño (mundo) de la abertura inferior de una malla, y su
    punto más alto. Sin abertura, usa la parte baja."""
    me, mw = head.data, np.array(head.matrix_world)
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
    use = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("edge_index", use)
    cnt = np.bincount(use, minlength=len(me.edges))
    E = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", E)
    E = E.reshape(-1, 2)[cnt == 1]
    links = {}
    for a, b in E.tolist():
        links.setdefault(a, []).append(b)
        links.setdefault(b, []).append(a)
    loops, seen = [], set()
    for v in links:
        if v in seen:
            continue
        comp, stack = [], [v]
        seen.add(v)
        while stack:
            x = stack.pop()
            comp.append(x)
            for y in links[x]:
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        if len(comp) >= 4:
            loops.append(V[comp])
    lo, hi = V[:, 2].min(), V[:, 2].max()
    loops = [q for q in loops if q[:, 2].mean() < lo + .4 * (hi - lo)]
    found = bool(loops)
    ring = (min(loops, key=lambda q: q[:, 2].mean()) if found
            else V[V[:, 2] < lo + .06 * (hi - lo)])
    a, b = ring.min(0), ring.max(0)
    return (a + b) / 2, np.maximum((b - a) / 2, 1e-6), hi, found


def fit_head(ob, move_head):
    """Con move_head coloca y escala la cabeza sobre el cuello. En ambos casos
    adapta la esfera del cuello a la abertura. No toca la malla de la cabeza."""
    s = ob.body_spheres
    head = s.head_object
    t = load_tree(ob)
    n = neck_node(t)
    if n < 0:
        return None
    mw = ob.matrix_world
    if move_head:
        cen, _, top, _ = neck_opening(head)
        ids = [i for i in range(len(t)) if t.T[i] == 'head']
        want = (t.bounds(ids)[1][2] - t.C[n][2]) * mw.to_scale().z
        f = want / max(top - cen[2], 1e-6)
        goal = mw @ Vector(t.C[n])
        head.matrix_world = (Matrix.Translation(goal) @ Matrix.Scale(f, 4)
                             @ Matrix.Translation(-Vector(cen)) @ head.matrix_world)
        bpy.context.view_layer.update()
    cen, half, _, found = neck_opening(head)
    k = mw.to_scale().x
    t.C[n] = mw.inverted() @ Vector(cen)
    r = float(np.sqrt(half[0] * half[1])) / k
    t.R[n] = r
    t.S[n] = (half[0] / k / r, half[1] / k / r, 1)
    t.Q[n] = (1, 0, 0, 0)
    commit(ob, t, follow=False)
    return found
