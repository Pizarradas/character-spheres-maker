# SPDX-License-Identifier: MIT
"""Convertir en malla y esqueleto."""
import bmesh
import bpy
import numpy as np
from bpy.props import BoolProperty
from mathutils import Vector

from ...anatomy import labels
from ...core import surface
from ..figure import (
    build_skin,
    fill_mesh,
    head_active,
    is_spheres,
    load_tree,
    neck_node,
    rebuild,
    to_object_mode,
    visible_tree,
)


def open_neck(me, t, n):
    """Corta la malla a la altura del cuello y deja el borde abierto."""
    cen = Vector(t.C[n])
    nrm = Vector(t.C[n] - t.C[t.P[n]]).normalized() if t.P[n] >= 0 else Vector((0, 0, 1))
    reach = float(t.R[n] * t.S[n].max()) * 1.7
    bm = bmesh.new()
    bm.from_mesh(me)
    faces = [f for f in bm.faces if (f.calc_center_median() - cen).length < reach]
    geom = list({v for f in faces for v in f.verts}) + list(
        {e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=cen, plane_no=nrm, dist=1e-7)
    top = [f for f in bm.faces if (f.calc_center_median() - cen).length < reach
           and (f.calc_center_median() - cen).dot(nrm) > 1e-7]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    bm.to_mesh(me)
    bm.free()


class BS_OT_convert(bpy.types.Operator):
    """Crea una malla normal, editable con cualquier herramienta de Blender.
Las esferas se conservan ocultas y puedes crear otra cuando quieras"""
    bl_idname = "body_spheres.convert"
    bl_label = "Crear malla"
    bl_options = {'REGISTER', 'UNDO'}

    armature: BoolProperty(name="Con esqueleto", default=False,
                           description="Añade un hueso por tramo, con pesos automáticos")

    levels: BoolProperty(
        name="Niveles de subdivisión", default=False,
        description="Con la piel ligera, guarda cada densidad como un nivel de Multirresolución: "
                    "corriges en el bajo y detallas en el alto")

    @classmethod
    def poll(cls, context):
        return is_spheres(context.object) and context.mode == 'OBJECT'

    def execute(self, context):
        src = context.object
        s = src.body_spheres
        t = visible_tree(src, load_tree(src))
        V, F, g = build_skin(s, t, s.resolution, clean=True)
        bad = surface.bad_edges(F)
        me = bpy.data.meshes.new(src.name + "_malla")
        fill_mesh(me, V, F)
        add_face_sets(me, g)
        full = load_tree(src)
        neck = neck_node(full) if head_active(src) else -1
        if neck >= 0:
            open_neck(me, full, neck)
        ob = link_result(context, src, me)
        if self.levels and s.join == 'ADAPTIVE' and s.density > 1 and neck < 0:
            split_levels(ob)
        if self.armature and t.segments():
            if not self._rig(context, src, ob, t, s.join not in ('FUSED', 'ADAPTIVE')):
                self.report({'WARNING'}, "Esqueleto creado, pero fallaron los pesos automáticos")
                return {'FINISHED'}
        msg = f"Malla creada: {len(me.vertices)} vértices. Las esferas siguen ocultas en la escena"
        if bad:
            msg += f" ({bad} aristas sin cerrar bien: cambia un poco el detalle)"
        self.report({'WARNING' if bad else 'INFO'}, msg)
        return {'FINISHED'}

    def _rig(self, context, src, ob, t, rigid):
        arm = bpy.data.armatures.new(src.name + "_esqueleto")
        rig = bpy.data.objects.new(arm.name, arm)
        ob.users_collection[0].objects.link(rig)
        rig.matrix_world = src.matrix_world.copy()
        ob.select_set(False)
        rig.select_set(True)
        context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        bones, sides = {}, t.sides()
        for i in t.order():
            p = int(t.P[i])
            if t.V[i]:
                continue
            if p < 0:           # hueso raíz: mueve la figura entera
                b = arm.edit_bones.new(f"Raíz_{i:02d}")
                b.head = t.C[i]
                b.tail = Vector(t.C[i]) + Vector((0, float(t.R[i]) * .7, 0))
                bones[i] = b
                continue
            j = t.pair(i)
            base = min(i, j) if j >= 0 else i
            side = "" if j < 0 else (".L" if sides[i] > 0 else ".R")
            b = arm.edit_bones.new(f"{labels.LABELS.get(t.T[i], 'Hueso')}_{base:02d}{side}")
            b.head, b.tail = t.C[p], t.C[i]
            if b.length < 1e-4:
                b.tail = b.head + Vector((0, 0, 1e-3))
            if p in bones:
                b.parent = bones[p]
                b.use_connect = bool(t.P[p] >= 0)
            bones[i] = b
        bones.clear()
        bpy.ops.object.mode_set(mode='OBJECT')
        ob.select_set(True)
        rig.show_in_front = True
        bpy.ops.object.parent_set(type='ARMATURE' if rigid else 'ARMATURE_AUTO')
        if rigid:
            rigid_weights(ob, rig)
        return any(v.groups for v in ob.data.vertices)


def split_levels(ob):
    """Recupera las densidades anteriores como niveles de Multirresolución."""
    m = ob.modifiers.new("Niveles", 'MULTIRES')
    bpy.ops.object.multires_rebuild_subdiv(modifier=m.name)
    m.levels = m.sculpt_levels = m.render_levels = m.total_levels


def add_face_sets(me, g):
    """Grupos de polígonos para el modo Esculpir."""
    a = me.attributes.new(".sculpt_face_set", 'INT', 'FACE')
    a.data.foreach_set("value", (g + 1).astype(np.int32))


def rigid_weights(ob, rig):
    """Cada pieza sigue por completo al hueso que tiene más cerca."""
    me = ob.data
    V = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", V)
    V = V.reshape(-1, 3)
    of = np.zeros(len(V), int)
    sets = me.attributes[".sculpt_face_set"].data
    for p, a in zip(me.polygons, sets):
        for v in p.vertices:
            of[v] = a.value
    bones = [(b.name, np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones]
    groups = {n: ob.vertex_groups.new(name=n) for n, _, _ in bones}
    for g in np.unique(of):
        ids = np.flatnonzero(of == g)
        c = (V[ids].min(0) + V[ids].max(0)) / 2
        best = min(bones, key=lambda b: _to_segment(c, b[1], b[2]))
        bone = rig.data.bones[best[0]]
        kind = bone.name.split("_")[0]
        if kind in (labels.LABELS['hand'], labels.LABELS['foot']):
            # la pieza entera gira desde la muñeca o el tobillo, no con un dedo
            while bone.parent and bone.parent.name.split("_")[0] == kind:
                bone = bone.parent
        groups[bone.name].add(ids.tolist(), 1.0, 'REPLACE')


def _to_segment(p, a, b):
    d = b - a
    u = np.clip((p - a) @ d / max(d @ d, 1e-12), 0, 1)
    return np.linalg.norm(p - a - d * u)


def link_result(context, src, me):
    ob = bpy.data.objects.new(src.name + "_malla", me)
    for c in src.users_collection:
        c.objects.link(ob)
    ob.matrix_world = src.matrix_world.copy()
    for o in context.selected_objects:
        o.select_set(False)
    src.hide_set(True)
    ob.select_set(True)
    context.view_layer.objects.active = ob
    return ob


class BS_OT_keep(bpy.types.Operator):
    """Guarda en un objeto aparte lo que has esculpido o editado sobre esta vista"""
    bl_idname = "body_spheres.keep"
    bl_label = "Conservar mis cambios"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return is_spheres(context.object)

    def execute(self, context):
        mode = context.object.mode
        to_object_mode(context)
        src = context.object
        me = src.data.copy()
        me.name = src.name + "_malla"
        link_result(context, src, me)
        rebuild(src)
        if mode in {'EDIT', 'SCULPT'}:
            bpy.ops.object.mode_set(mode=mode)
        self.report({'INFO'}, "Tus cambios están en un objeto aparte")
        return {'FINISHED'}


CLASSES = (BS_OT_convert, BS_OT_keep)
