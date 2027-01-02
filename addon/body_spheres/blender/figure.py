# SPDX-License-Identifier: MIT
"""Paso entre el objeto de Blender y el árbol de esferas."""
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..anatomy import proportions, skeleton
from ..core import adaptive, mannequin, pieces, rotation, spheres, surface, tree
from .materials import JOINT_MAT, ensure_materials, group_colors

# Resolución de la piel mientras se arrastra: se adapta para ir fluido
DRAG_MIN, DRAG_MAX, DRAG_TIME = 40, 90, 0.12

# Hasta esta densidad la malla ligera se ve con sus caras planas
FACETED = 2


_drag_res = 60


KEYS = [p[0] for p in proportions.PROPS]


_busy = False       # evita que los deslizadores se apliquen al restaurarlos


def is_busy():
    return _busy


def is_spheres(ob):
    return bool(ob and ob.type == 'MESH' and ob.body_spheres.enabled)


def load_tree(ob):
    ns = ob.body_spheres.nodes
    n = len(ns)
    C, R, S, Q = np.empty(n * 3), np.empty(n), np.empty(n * 3), np.empty(n * 4)
    P, M, W = (np.empty(n, np.int32) for _ in range(3))
    for name, arr in (("co", C), ("radius", R), ("parent", P), ("mirror", M),
                      ("shape", S), ("rot", Q), ("volume", W)):
        ns.foreach_get(name, arr)
    J = np.empty(n * 2)
    ns.foreach_get("seam", J)
    F, U = np.empty(n), np.empty(n, np.int32)
    ns.foreach_get("fold", F)
    ns.foreach_get("uid", U)
    return tree.Tree(C, R, P, M, S, Q, [x.tag for x in ns], W, [x.label for x in ns], J, F, U)


def save_tree(ob, t):
    s = ob.body_spheres
    ns = s.nodes
    while len(ns) > len(t):
        ns.remove(len(ns) - 1)
    while len(ns) < len(t):
        ns.add()
    for n, c, r, p, m, sh, q, tag, v, name, j, f, u in zip(ns, t.C, t.R, t.P, t.M, t.S, t.Q,
                                                           t.T, t.V, t.N, t.J, t.F, t.U):
        n.co, n.radius, n.parent, n.mirror = c, r, int(p), int(m)
        n.shape, n.rot, n.tag = sh, q, tag
        n.volume, n.label, n.seam = int(v), name, j
        n.fold, n.uid = f, int(u)
    if s.active >= len(t):
        s.active = -1


def head_active(ob):
    """¿Hay una cabeza propia acoplada y sigue existiendo en la escena?"""
    s = ob.body_spheres
    return bool(s.head_on and s.head_object and s.head_object.users_collection)


def _follow_head(ob, old, new):
    """La cabeza propia acompaña al cuello: posición, giro y tamaño."""
    head = ob.body_spheres.head_object
    n = neck_node(new)
    if n < 0 or len(old) != len(new) or neck_node(old) != n:
        return
    if head.parent and head.parent != ob and is_spheres(head.parent):
        return              # es la cabeza de otra figura (copia duplicada)
    h = next(c for c in new.links_from(n) if new.T[c] == 'head')
    if (np.allclose(old.C[n], new.C[n], atol=1e-7) and np.allclose(old.Q[h], new.Q[h], atol=1e-6)
            and abs(old.R[h] / new.R[h] - 1) < 1e-6):
        return
    q = rotation.qmul(new.Q[h], rotation.qconj(old.Q[h]))
    m = (Matrix.Translation(Vector(new.C[n])) @ Matrix(rotation.qmat(q).tolist()).to_4x4()
         @ Matrix.Scale(float(new.R[h] / old.R[h]), 4)
         @ Matrix.Translation(-Vector(old.C[n])))
    mw = ob.matrix_world
    head.matrix_world = mw @ m @ mw.inverted() @ head.matrix_world


def commit(ob, t, follow=True):
    if ob.body_spheres.pure:
        t.S[:] = 1
    if follow and head_active(ob):
        _follow_head(ob, load_tree(ob), t)
    save_tree(ob, t)
    ob.body_spheres.rev += 1
    rebuild(ob, t)


def get_props(ob):
    s = ob.body_spheres
    return [getattr(s, "p_" + k) for k in KEYS] + [s.vol_amount]


def put_props(ob, values):
    """Coloca los deslizadores sin volver a aplicarlos."""
    global _busy
    _busy = True
    try:
        for k, v in zip(KEYS, values):
            setattr(ob.body_spheres, "p_" + k, v)
        ob.body_spheres.p_last = values[:len(KEYS)]
        if len(values) > len(KEYS):
            ob.body_spheres.vol_amount = ob.body_spheres.vol_last = values[len(KEYS)]
    finally:
        _busy = False


def set_type(ob, tree, kind):
    """Lleva los deslizadores a un tipo de cuerpo, conservando lo manual."""
    goal = [proportions.TYPES[kind][2].get(k, 1.0) for k in KEYS]
    for k, a, b in zip(KEYS, get_props(ob), goal):
        if abs(b / a - 1) > 1e-6:
            proportions.apply_proportion(tree, k, b / a)
    put_props(ob, goal)


def fill_mesh(me, V, F, mats=None):
    me.clear_geometry()
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    me.loops.add(len(F) * 4)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32))
    if mats is not None:
        me.polygons.foreach_set("material_index", np.asarray(mats, np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.update()


def visible_tree(ob, tree):
    """Con cabeza propia acoplada no se muestran las esferas de la cabeza."""
    return tree.without('head') if head_active(ob) else tree


def part_groups(tree):
    """Grupo de cada esfera: su parte del cuerpo y su lado. Las cuencas y las piezas
    sueltas van aparte."""
    sides = tree.sides()
    names = [f"{tree.T[i]} {sides[i] < 0} {tree.V[i] if tree.V[i] in (-1, 2) else 0}"
             for i in range(len(tree))]
    return np.unique(names, return_inverse=True)[1].reshape(-1)


def build_skin(s, tree, res, fast=False, clean=False):
    """Vértices, caras y grupos según el acabado elegido."""
    if s.join == 'ADAPTIVE':
        V, F, own = adaptive.adaptive_mesh(tree, min(s.density, 2) if fast else s.density, s.spans,
                                           web=s.web)
        return V, F, part_groups(tree)[own[F].min(1)]
    if s.join == 'CUT':
        return mannequin.mannequin_mesh(tree, res, s.blend, s.smooth, s.curve, fast, s.gap)
    if s.join == 'PIECES':
        return pieces.pieces_mesh(tree, res, s.blend, s.smooth, s.curve, fast)
    if clean:
        V, F, _ = surface.clean_skin(tree, res, s.blend, s.smooth, s.curve)
    else:
        V, F = surface.skin_mesh(tree, res, s.blend, s.smooth, s.curve, fast)
    g = None
    if clean or (s.show_groups and not fast):
        g = pieces.face_groups(tree, V, F, res, s.curve)
    return V, F, g


def rebuild(ob, tree=None, fast=False):
    s = ob.body_spheres
    tree = visible_tree(ob, tree or load_tree(ob))
    ensure_materials(ob.data)
    if not len(tree) or ob.mode != 'OBJECT':
        return
    if s.show_skin:
        global _drag_res
        res = min(s.resolution, _drag_res) if fast else s.resolution
        start = time.perf_counter()
        V, F, g = build_skin(s, tree, res, fast)
        if fast:
            f = (DRAG_TIME / max(time.perf_counter() - start, 1e-3)) ** 0.4
            _drag_res = int(np.clip(_drag_res * np.clip(f, 0.75, 1.15), DRAG_MIN, DRAG_MAX))
        fill_mesh(ob.data, V, F, group_colors(g) if s.show_groups and g is not None
                  else np.full(len(F), 2))
        if s.join == 'ADAPTIVE' and s.density <= FACETED:
            ob.data.polygons.foreach_set("use_smooth", np.zeros(len(F), bool))
    elif s.pure:
        fill_mesh(ob.data, *spheres.chain_mesh(tree))
    else:
        V, F, m = spheres.spheres_mesh(tree)
        per = len(spheres.SPHERE_FACES)
        m[:len(tree) * per][np.repeat(skeleton.joints(tree), per)] = JOINT_MAT
        fill_mesh(ob.data, V, F, m)


def new_object(context, name, tree):
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    ob.location = context.scene.cursor.location
    context.collection.objects.link(ob)
    for o in context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    context.view_layer.objects.active = ob
    ob.body_spheres.enabled = True
    commit(ob, tree)
    return ob


def to_object_mode(context):
    if context.object and context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')


def neck_node(t):
    for i in range(len(t)):
        if t.T[i] == 'head' and t.P[i] >= 0 and t.T[t.P[i]] != 'head':
            return int(t.P[i])
    return -1
