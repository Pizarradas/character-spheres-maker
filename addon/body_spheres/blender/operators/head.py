# SPDX-License-Identifier: GPL-3.0-or-later
"""Cabeza propia."""
import bpy
from bpy.props import BoolProperty
from mathutils import Matrix

from ..figure import load_tree, neck_node
from ..own_head import fit_head
from .base import Base


class BS_OT_head_fit(Base, bpy.types.Operator):
    """Coloca tu cabeza sobre el cuello y adapta el cuello a su abertura"""
    bl_idname = "body_spheres.head_fit"
    bl_label = "Colocar cabeza"

    move: BoolProperty(default=True, options={'HIDDEN'})

    def execute(self, context):
        ob = context.object
        s = ob.body_spheres
        if s.head_object is None:
            self.report({'WARNING'}, "Elige antes el objeto de la cabeza")
            return {'CANCELLED'}
        if neck_node(load_tree(ob)) < 0:
            self.report({'WARNING'}, "La figura necesita esferas de cabeza como referencia: "
                                     "añade la pieza «Cabeza»")
            return {'CANCELLED'}
        if not s.head_on:
            head = s.head_object
            s.head_matrix = [v for row in head.matrix_world for v in row]
            s.head_on = True
            if head.parent is None:     # para que siga a la figura al moverla
                mw = head.matrix_world.copy()
                head.parent = ob
                head.matrix_parent_inverse = ob.matrix_world.inverted()
                head.matrix_world = mw
        if not fit_head(ob, self.move):
            self.report({'INFO'}, "Esa malla no tiene abertura de cuello: uso su parte baja")
        return {'FINISHED'}


class BS_OT_head_release(Base, bpy.types.Operator):
    """Devuelve tu cabeza a donde estaba y recupera la de esferas"""
    bl_idname = "body_spheres.head_release"
    bl_label = "Soltar cabeza"

    def execute(self, context):
        s = context.object.body_spheres
        if s.head_on and s.head_object:
            if s.head_object.parent == context.object:
                s.head_object.parent = None
            m = list(s.head_matrix)
            s.head_object.matrix_world = Matrix([m[k:k + 4] for k in (0, 4, 8, 12)])
        s.head_on = False
        return {'FINISHED'}


CLASSES = (BS_OT_head_fit, BS_OT_head_release)
