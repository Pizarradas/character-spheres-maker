# SPDX-License-Identifier: MIT
"""Proporciones, poses y edición de la esfera elegida."""
import json

import bpy
from bpy.props import EnumProperty, IntProperty

from ...anatomy import poses, skeleton
from ...core import review
from ..figure import commit, load_tree, set_type
from .base import TYPE_ITEMS, Base


class BS_OT_type(Base, bpy.types.Operator):
    """Lleva la figura actual a este tipo de cuerpo. Respeta pose y cambios a mano"""
    bl_idname = "body_spheres.set_type"
    bl_label = "Aplicar tipo de cuerpo"

    kind: EnumProperty(name="Tipo", items=TYPE_ITEMS)

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        set_type(ob, t, self.kind)
        commit(ob, t)
        return {'FINISHED'}


class BS_OT_pose(Base, bpy.types.Operator):
    """Coloca la figura en esta pose. Cambia ángulos, no proporciones"""
    bl_idname = "body_spheres.pose"
    bl_label = "Pose"

    kind: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        if not poses.pose(t, self.kind):
            self.report({'WARNING'}, "Las poses necesitan dos brazos y dos piernas")
            return {'CANCELLED'}
        commit(ob, t)
        if 'arm2' in poses.POSES[self.kind][2]:
            ob.body_spheres.symmetry = False
            self.report({'INFO'}, "Pose asimétrica: he desactivado la simetría")
        elif t.is_symmetric():
            ob.body_spheres.symmetry = True
        return {'FINISHED'}


class BS_OT_silhouette(bpy.types.Operator):
    """Muestra todo en negro para juzgar solo el contorno. Pulsa otra vez para volver"""
    bl_idname = "body_spheres.silhouette"
    bl_label = "Silueta"

    KEYS = ("type", "light", "color_type", "background_type")
    COLORS = ("single_color", "background_color")

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    def execute(self, context):
        w = context.window_manager.body_spheres
        sh = context.space_data.shading
        if not w.silhouette:
            w.shading = json.dumps({
                **{k: getattr(sh, k) for k in self.KEYS},
                **{k: list(getattr(sh, k)) for k in self.COLORS},
                'overlays': context.space_data.overlay.show_overlays})
            sh.type = 'SOLID'
            sh.light, sh.color_type = 'FLAT', 'SINGLE'
            sh.background_type = 'VIEWPORT'
            sh.single_color = (0.01, 0.01, 0.01)
            sh.background_color = (0.75, 0.75, 0.75)
            context.space_data.overlay.show_overlays = False
        else:
            old = json.loads(w.shading)
            sh.type = 'SOLID'
            for k in ("light", "color_type", "background_type", *self.COLORS, "type"):
                setattr(sh, k, old[k])
            context.space_data.overlay.show_overlays = old['overlays']
        w.silhouette = not w.silhouette
        return {'FINISHED'}


class BS_OT_symmetrize(Base, bpy.types.Operator):
    """Copia un lado sobre el otro, por ejemplo tras editar sin simetría"""
    bl_idname = "body_spheres.symmetrize"
    bl_label = "Igualar lados"

    side: EnumProperty(name="Copiar", items=[
        ('POS', "De +X a -X", "El lado izquierdo de la figura manda"),
        ('NEG', "De -X a +X", "El lado derecho de la figura manda")])

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        n = len(t)
        t.symmetrize(self.side == 'POS')
        if len(t) != n:
            ob.body_spheres.active = -1
        commit(ob, t)
        return {'FINISHED'}


class BS_OT_round(Base, bpy.types.Operator):
    """Devuelve a la esfera elegida su forma redonda"""
    bl_idname = "body_spheres.round"
    bl_label = "Volver a esfera"

    def execute(self, context):
        s = context.object.body_spheres
        if s.active < 0:
            return {'CANCELLED'}
        s.sel_shape = (1, 1, 1)
        return {'FINISHED'}


class BS_OT_select(Base, bpy.types.Operator):
    """Elige este volumen para editarlo"""
    bl_idname = "body_spheres.select"
    bl_label = "Elegir"

    index: IntProperty(options={'HIDDEN'})

    def execute(self, context):
        context.object.body_spheres.active = self.index
        return {'FINISHED'}


class BS_OT_delete(Base, bpy.types.Operator):
    """Borra lo elegido, sea una esfera o un volumen"""
    bl_idname = "body_spheres.delete"
    bl_label = "Borrar"

    def execute(self, context):
        ob = context.object
        s = ob.body_spheres
        t = load_tree(ob)
        if not 0 <= s.active < len(t) or not t.delete(s.active, s.symmetry):
            self.report({'WARNING'}, "La primera esfera no se puede borrar")
            return {'CANCELLED'}
        commit(ob, t)
        s.active = -1
        return {'FINISHED'}


class BS_OT_support(Base, bpy.types.Operator):
    """Pone una esfera de apoyo a cada lado de la articulación elegida, para que al doblarla
conserve su grosor. Sin nada elegido, lo hace en codos y rodillas"""
    bl_idname = "body_spheres.support"
    bl_label = "Reforzar articulación"

    def execute(self, context):
        ob = context.object
        s = ob.body_spheres
        t = load_tree(ob)
        if 0 <= s.active < len(t):
            ids = [t.host(s.active)]
        else:
            pivots = skeleton.joints(t)
            ids = [i for i in range(len(t)) if pivots[i] and t.T[i] in ('arm', 'leg')
                   and any(t.T[k] == t.T[i] for k in t.links_from(i))]
            if s.symmetry:
                ids = [i for i in ids if not -1 < t.pair(i) < i]
        made = sum(t.support(i, s.symmetry) for i in ids)
        if not made:
            self.report({'WARNING'}, "Nada que reforzar: elige una articulación con sitio a los dos lados")
            return {'CANCELLED'}
        commit(ob, t)
        self.report({'INFO'}, "Esferas de apoyo añadidas")
        return {'FINISHED'}


class BS_OT_review(Base, bpy.types.Operator):
    """Busca lo que dará una malla apretada o plegada y propone cómo arreglarlo"""
    bl_idname = "body_spheres.review"
    bl_label = "Revisar figura"
    bl_options = {'REGISTER'}

    def execute(self, context):
        ob = context.object
        found = review.review(load_tree(ob))
        w = context.window_manager.body_spheres
        w.review = json.dumps([ob.name, ob.body_spheres.rev, found])
        self.report({'INFO'}, f"{len(found)} avisos" if found else "Todo en orden")
        return {'FINISHED'}


CLASSES = (BS_OT_type, BS_OT_pose, BS_OT_support, BS_OT_review, BS_OT_silhouette,
           BS_OT_symmetrize, BS_OT_round, BS_OT_select, BS_OT_delete)
