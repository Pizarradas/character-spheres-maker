# SPDX-License-Identifier: MIT
"""Capa de volúmenes."""
import bpy
import numpy as np
from bpy.props import EnumProperty

from ...anatomy import volumes as volume_layer
from ..figure import commit, load_tree
from .base import Base


class BS_OT_volume_add(Base, bpy.types.Operator):
    """Añade un volumen al frente de la esfera elegida. Para ponerlo en un punto
concreto usa la herramienta Volumen y arrastra sobre la figura"""
    bl_idname = "body_spheres.volume_add"
    bl_label = "Añadir volumen"

    sign: EnumProperty(items=[('ADD', "Abultar", ""), ('CARVE', "Hundir", "")])

    def execute(self, context):
        ob = context.object
        s = ob.body_spheres
        if not 0 <= s.active < len(s.nodes):
            self.report({'WARNING'}, "Elige antes una esfera")
            return {'CANCELLED'}
        t = load_tree(ob)
        h = t.host(s.active)
        co = t.C[h] - (0, np.linalg.norm(t.shapes()[h][1]) * .85, 0)
        i = t.add_volume(h, co, t.R[h] * (.35 if s.pure else .5), s.symmetry, 1 if self.sign == 'ADD' else -1)
        commit(ob, t)
        s.active = i
        return {'FINISHED'}


class BS_OT_volume_set(Base, bpy.types.Operator):
    """Añade un conjunto de volúmenes que después puedes retocar uno a uno"""
    bl_idname = "body_spheres.volume_set"
    bl_label = "Añadir conjunto"

    kind: EnumProperty(items=[
        ('MUSCLES', "Musculatura", "Músculos principales, en personas y cuadrúpedos"),
        ('FACE', "Rostro", "Cuencas, nariz y pómulos")])

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        if ob.body_spheres.pure and self.kind == 'FACE':
            if not volume_layer.add_sockets(t):
                self.report({'WARNING'}, "La figura necesita esferas de cabeza en el eje central")
                return {'CANCELLED'}
            commit(ob, t)
            ob.body_spheres.active = -1
            return {'FINISHED'}
        n = (volume_layer.add_muscles(t, ob.body_spheres.vol_amount) if self.kind == 'MUSCLES'
             else volume_layer.add_face(t))
        if not n:
            self.report({'WARNING'}, "Esta figura no tiene brazos ni patas donde ponerlos"
                        if self.kind == 'MUSCLES' else
                        "Solo funciona en cabezas erguidas, como la humana")
            return {'CANCELLED'}
        commit(ob, t)
        ob.body_spheres.active = -1
        return {'FINISHED'}


class BS_OT_volume_clear(Base, bpy.types.Operator):
    """Quita todos los volúmenes de la figura"""
    bl_idname = "body_spheres.volume_clear"
    bl_label = "Quitar todos"

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        volume_layer.remove_volumes(t)
        commit(ob, t)
        ob.body_spheres.active = -1
        return {'FINISHED'}


CLASSES = (BS_OT_volume_add, BS_OT_volume_set, BS_OT_volume_clear)
