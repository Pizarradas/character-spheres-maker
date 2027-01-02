# SPDX-License-Identifier: MIT
"""Actualizar una malla desde sus esferas sin perder lo pintado ni lo esculpido.

Al crear la malla se guarda su forma de partida en un atributo y una copia del árbol.
Lo esculpido es la diferencia con esa forma; lo demás (color, pesos, materiales) se
busca en el punto de la superficie que corresponde."""
import json

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from ..anatomy import storage
from ..core.carry import Carry, undo

BASE = "bs_base"                # forma de partida de cada vértice
BACKUP = "body_spheres_copia"   # marca la copia de seguridad
FULL, NONE = .5, 1.1            # distancia, en radios, hasta la que se conserva lo esculpido
ALIKE = .5                      # desajuste máximo, en radios, para dar por iguales dos mallas
FIELDS = {'FLOAT': ("value", 1, np.float32), 'INT': ("value", 1, np.int32),
          'BOOLEAN': ("value", 1, bool), 'FLOAT_VECTOR': ("vector", 3, np.float32),
          'FLOAT2': ("vector", 2, np.float32), 'FLOAT_COLOR': ("color", 4, np.float32),
          'BYTE_COLOR': ("color", 4, np.float32)}
SMOOTH = {'FLOAT', 'FLOAT_VECTOR', 'FLOAT2', 'FLOAT_COLOR', 'BYTE_COLOR'}
OWN = {"position", BASE, ".sculpt_face_set", ".select_vert", ".select_poly", ".select_edge",
       ".hide_vert", ".hide_poly", ".hide_edge", ".corner_vert", ".corner_edge", ".edge_verts"}


def read(data, field, size=1, kind=np.float32):
    a = np.empty(len(data) * size, kind)
    data.foreach_get(field, a)
    return a.reshape(-1, size) if size > 1 else a


def name_spheres(ob):
    """Da identidad a las esferas que aún no la tienen."""
    nodes, seen = ob.body_spheres.nodes, set()
    last = max((n.uid for n in nodes), default=0)
    for n in nodes:
        if n.uid <= 0 or n.uid in seen:
            last += 1
            n.uid = last
        seen.add(n.uid)


def remember(src, ob, tree):
    """Guarda en la malla de qué esferas sale y cómo era al crearla."""
    me = ob.data
    a = me.attributes.get(BASE)
    if a is None:
        a = me.attributes.new(BASE, 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set("vector", read(me.vertices, "co", 3).ravel())
    link(src, ob, tree)


def link(src, ob, tree):
    """Apunta en la malla sus esferas y cómo son ahora."""
    ob.body_spheres.source = src
    ob.body_spheres.origin = json.dumps(
        {**storage.figure_to_dict(tree, ()), 'U': tree.U.tolist()}, separators=(',', ':'))


def origin_tree(ob):
    d = json.loads(ob.body_spheres.origin)
    t = storage.dict_to_figure(d)
    t.U = np.array(d['U'], int)
    return t


def is_linked(ob):
    """¿Es una malla creada desde unas esferas que siguen en la escena?"""
    if not ob or ob.type != 'MESH' or ob.body_spheres.enabled or ob.get(BACKUP):
        return False
    src = ob.body_spheres.source
    return bool(ob.body_spheres.origin and src and src.users_collection)


def shares_spheres(ob, tree):
    return Carry(tree, origin_tree(ob)).ok


def meshes_of(src):
    return [o for o in bpy.context.scene.objects if is_linked(o) and o.body_spheres.source == src]


def obstacle(ob):
    """Motivo por el que esta malla no se puede actualizar, o None."""
    if ob.data.attributes.get(BASE) is None:
        return "La malla ha perdido su forma de partida, por ejemplo al rehacerla con Remesh"
    if ob.data.shape_keys:
        return "La malla tiene claves de forma"
    if any(m.type == 'MULTIRES' for m in ob.modifiers):
        return "La malla tiene niveles de Multirresolución: aplícalos antes"
    return None


def backup(ob):
    """Copia oculta de la malla tal como estaba. Solo se guarda la última."""
    for o in [o for o in bpy.data.objects if o.get(BACKUP) == ob.name]:
        me = o.data
        bpy.data.objects.remove(o)
        if not me.users:
            bpy.data.meshes.remove(me)
    old = ob.copy()
    old.data = ob.data.copy()
    old.name = ob.name + "_anterior"
    old[BACKUP] = ob.name
    for c in ob.users_collection:
        c.objects.link(old)
    old.hide_set(True)
    old.hide_render = True
    return old


def _faces(me):
    """Caras de cuatro lados, o None si hay de otro tipo."""
    if len(me.loops) != 4 * len(me.polygons):
        return None
    start = read(me.polygons, "loop_start", 1, np.int32)
    if not (start == np.arange(len(start)) * 4).all():
        return None
    return read(me.loops, "vertex_index", 1, np.int32).reshape(-1, 4)


def _fade(far, size):
    return np.clip((NONE - far / np.maximum(size, 1e-9)) / (NONE - FULL), 0, 1)


def update(ob, tree, me):
    """Lleva a `ob` la piel nueva `me`. Devuelve si la malla es la misma, solo movida."""
    old = ob.data
    carry = Carry(tree, origin_tree(ob))
    V = read(me.vertices, "co", 3).astype(float)
    at, M, s, size = carry(V, read(me.vertex_normals, "vector", 3))
    base = read(old.attributes[BASE].data, "vector", 3)
    co = read(old.vertices, "co", 3)
    F = _faces(old)
    if (F is not None and len(old.vertices) == len(V) and np.array_equal(F, _faces(me))
            and np.percentile(np.linalg.norm(at - base, axis=1) / (size * s), 99) < ALIKE):
        # Mismas caras: basta con mover los vértices y nada más se toca
        D = undo(M, s, co - base)
        old.attributes[BASE].data.foreach_set("vector", V.astype(np.float32).ravel())
        old.vertices.foreach_set("co", (V + D).astype(np.float32).ravel())
        old.update()
        bpy.data.meshes.remove(me)
        return True
    _rebuild(ob, old, me, _Surface(old, base), (V, at, M, s, size), co - base)
    return False


class _Surface:
    """La malla anterior en su forma de partida, para buscar puntos en ella."""

    def __init__(self, me, base):
        me.calc_loop_triangles()
        tris = me.loop_triangles
        self.V = base.astype(float)
        self.T = read(tris, "vertices", 3, np.int32)
        self.L = read(tris, "loops", 3, np.int32)
        self.P = read(tris, "polygon_index", 1, np.int32)
        self.tree = BVHTree.FromPolygons(self.V.tolist(), self.T.tolist())

    def find(self, X):
        """Triángulo más cercano, pesos de sus esquinas y distancia."""
        hits = [self.tree.find_nearest(x) for x in X.tolist()]
        k = np.array([h[2] for h in hits], int)
        p = np.array([h[0][:] for h in hits])
        a, b, c = (self.V[self.T[k, j]] for j in range(3))
        u, v, w = b - a, c - a, p - a
        uu, uv, vv = (np.einsum('ij,ij->i', x, y) for x, y in ((u, u), (u, v), (v, v)))
        wu, wv = np.einsum('ij,ij->i', w, u), np.einsum('ij,ij->i', w, v)
        den = uu * vv - uv * uv
        flat = den < 1e-30
        den = np.where(flat, 1, den)
        y = np.where(flat, 0, (vv * wu - uv * wv) / den)
        z = np.where(flat, 0, (uu * wv - uv * wu) / den)
        W = np.clip(np.stack([1 - y - z, y, z], 1), 0, None)
        return k, W / W.sum(1, keepdims=True), np.array([h[3] for h in hits])


def _rebuild(ob, old, me, surface, place, sculpted):
    V, at, M, s, size = place
    k, W, far = surface.find(at)
    D = np.einsum('ij,ijk->ik', W, sculpted[surface.T[k]])
    D = undo(M, s, D) * _fade(far, size * s)[:, None]
    a = me.attributes.new(BASE, 'FLOAT_VECTOR', 'POINT')
    a.data.foreach_set("vector", V.astype(np.float32).ravel())
    me.vertices.foreach_set("co", (V + D).astype(np.float32).ravel())
    me.update()
    for m in old.materials:
        me.materials.append(m)
    _attributes(old, me, surface, at, k, W)
    weights = _weights(ob, old)
    groups, chosen = [(g.name, g.lock_weight) for g in ob.vertex_groups], ob.vertex_groups.active_index
    name = old.name
    ob.data = me                # los grupos van con la malla: se vuelven a crear
    if weights is not None:
        ob.vertex_groups.clear()
        new = np.einsum('ij,ijg->ig', W, weights[surface.T[k]])
        for g, (title, lock) in enumerate(groups):
            group = ob.vertex_groups.new(name=title)
            for i in np.flatnonzero(new[:, g] > 1e-4).tolist():
                group.add([i], float(new[i, g]), 'REPLACE')
            group.lock_weight = lock
        ob.vertex_groups.active_index = chosen
    if not old.users:
        bpy.data.meshes.remove(old)
        me.name = name


def _weights(ob, me):
    if not ob.vertex_groups:
        return None
    out = np.zeros((len(me.vertices), len(ob.vertex_groups)), np.float32)
    for v in me.vertices:
        for g in v.groups:
            out[v.index, g.group] = g.weight
    return out


def _attributes(old, me, surface, at, k, W):
    """Colores, máscaras, materiales y demás datos de vértice, esquina y cara."""
    todo = {'POINT': [], 'CORNER': [], 'FACE': []}
    for a in old.attributes:
        layer = a.data_type == 'FLOAT2' and a.domain == 'CORNER'       # coordenadas UV
        if a.name not in OWN and not layer and a.data_type in FIELDS and a.domain in todo:
            todo[a.domain].append(a.name)
    F = _faces(me)
    mid = at[F].mean(1)

    def put(names, pick, W):
        for name in names:
            a = old.attributes[name]
            kind, domain = a.data_type, a.domain
            field, n, dtype = FIELDS[kind]
            x = read(a.data, field, n, dtype)
            if W is None:
                x = x[pick]
            elif kind in SMOOTH:
                x = np.einsum('ij,ij...->i...', W, x[pick])
            else:
                x = x[pick[np.arange(len(pick)), W.argmax(1)]]
            b = me.attributes.get(name) or me.attributes.new(name, kind, domain)
            b.data.foreach_set(field, np.ascontiguousarray(x, dtype).ravel())
    put(todo['POINT'], surface.T[k], W)
    if todo['CORNER']:
        # algo hacia dentro de la cara, para no emborronar los cortes de color
        kc, Wc, _ = surface.find((at[F] * .9 + mid[:, None] * .1).reshape(-1, 3))
        put(todo['CORNER'], surface.L[kc], Wc)
    if todo['FACE']:
        put(todo['FACE'], surface.P[surface.find(mid)[0]], None)
    colors = old.color_attributes
    if colors.active_color_name in me.color_attributes:
        me.color_attributes.active_color_name = colors.active_color_name
    if 0 <= colors.render_color_index < len(colors):
        name = colors[colors.render_color_index].name
        me.color_attributes.render_color_index = me.color_attributes.find(name)
