# SPDX-License-Identifier: MIT
"""Crear figuras nuevas."""
import random

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty

from ...anatomy import poses, proportions
from ...catalog import characters as character_catalog
from ...catalog import figures, mannequins
from ...core import tree
from ..figure import commit, load_tree, new_object, to_object_mode
from .base import Base


def only_spheres(ob, join='ADAPTIVE'):
    """Marca la figura como hecha solo con esferas y elige su acabado."""
    s = ob.body_spheres
    s.pure = True
    s.join = join
    s.web = .4
    return ob


class BS_OT_new(bpy.types.Operator):
    """Empieza de cero con una sola esfera: criaturas, objetos, lo que sea"""
    bl_idname = "body_spheres.new"
    bl_label = "Esfera suelta"
    bl_options = {'REGISTER', 'UNDO'}

    radius: FloatProperty(name="Radio", default=0.15, min=0.001, unit='LENGTH')

    def execute(self, context):
        to_object_mode(context)
        only_spheres(new_object(context, "Esferas", tree.Tree([(0, 0, 0)], [self.radius], [-1], [0])))
        return {'FINISHED'}


class BS_OT_figure(bpy.types.Operator):
    """Figura construida solo con esferas y sus enlaces, sin formas achatadas"""
    bl_idname = "body_spheres.figure"
    bl_label = "Figura de esferas"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Figura", items=[(k, *v) for k, v in figures.FIGURES.items()])
    height: FloatProperty(name="Altura", default=1.75, min=0.05, unit='LENGTH')
    pose: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])

    def execute(self, context):
        to_object_mode(context)
        t = figures.figure(self.kind)
        lo, hi = t.bounds()
        proportions.scale_all(t, self.height / (hi[2] - lo[2]))
        if self.pose != 'A':
            poses.pose(t, self.pose)
        ob = only_spheres(new_object(context, figures.FIGURES[self.kind][0], t))
        ob.body_spheres.symmetry = t.is_symmetric()
        if (t.V < 0).any():
            ob.body_spheres.density = 3     # con menos, las cuencas de la cara salen arrugadas
        return {'FINISHED'}


class BS_OT_only_spheres(Base, bpy.types.Operator):
    """Convierte esta figura en una hecha solo con esferas. Quita las formas achatadas y los volúmenes"""
    bl_idname = "body_spheres.only_spheres"
    bl_label = "Pasar a solo esferas"

    def execute(self, context):
        ob = context.object
        commit(ob, load_tree(ob).only_spheres())
        ob.body_spheres.active = -1
        only_spheres(ob)
        return {'FINISHED'}


SPECIES_ITEMS = [(k, v[0], "") for k, v in character_catalog.SPECIES.items()]


SHAPE_ITEMS = [('AUTO', "La de la especie", "Forma pensada para esa especie")] + [
    (k, v[0], v[1]) for k, v in character_catalog.BODIES.items()]


class BS_OT_hero(bpy.types.Operator):
    """Maniquí con juntas hecho solo con esferas, listo para posar o esculpir encima"""
    bl_idname = "body_spheres.hero"
    bl_label = "Maniquí"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Figura", items=[
        (k, v['name'], v['about']) for k, v in mannequins.FIGURES.items()])
    exaggeration: FloatProperty(
        name="Exageración", default=1, min=0, max=1.6, soft_min=.5,
        description="Contraste entre masas y articulaciones")
    head: FloatProperty(name="Cabeza", default=1, min=.5, max=2)
    height: FloatProperty(name="Altura", default=1.75, min=0.05, unit='LENGTH')
    pose: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])
    own_pose: BoolProperty(name="Pose propia", default=True,
                           description="Brazos caídos de serie; desactívalo para elegir pose")

    def execute(self, context):
        to_object_mode(context)
        t = mannequins.mannequin(self.kind, self.exaggeration, self.head)
        lo, hi = t.bounds()
        proportions.scale_all(t, self.height / (hi[2] - lo[2]))
        if not self.own_pose:
            poses.pose(t, self.pose)
        ob = new_object(context, mannequins.FIGURES[self.kind]['name'], t)
        s = ob.body_spheres
        s.symmetry = t.is_symmetric()
        s.resolution, s.smooth = 260, 3
        s.curve = mannequins.FIGURES[self.kind]['curve']
        only_spheres(ob, 'CUT')
        s.show_skin = True
        return {'FINISHED'}


class BS_OT_character(bpy.types.Operator):
    """Personaje estilizado: combina una especie con una forma de cuerpo"""
    bl_idname = "body_spheres.character"
    bl_label = "Personaje estilizado"
    bl_options = {'REGISTER', 'UNDO'}

    species: EnumProperty(name="Especie", items=SPECIES_ITEMS)
    shape: EnumProperty(name="Cuerpo", items=SHAPE_ITEMS)
    exaggeration: FloatProperty(
        name="Exageración", default=1, min=0, max=1.8, soft_min=.5,
        description="Contraste entre lo grueso y lo fino. Más alto, más caricatura")
    head: FloatProperty(name="Cabeza", default=1, min=.4, max=2.5)
    hands: EnumProperty(name="Manos", items=[
        ('AUTO', "4 dedos", ""), ('5', "5 dedos", ""), ('0', "Manopla", "")])
    height: FloatProperty(name="Altura", default=1.5, min=0.05, unit='LENGTH')
    pose: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])
    pieces: BoolProperty(name="Por piezas", default=True,
                         description="Masas separadas y solapadas")

    def execute(self, context):
        to_object_mode(context)
        t = character_catalog.character(self.species, self.shape, self.exaggeration,
                                 self.head, self.hands)
        proportions.scale_all(t, self.height)
        posed = self.pose == 'A' or poses.pose(t, self.pose)
        if not posed:
            self.report({'INFO'}, "Las poses necesitan brazos: con alas se queda en A")
        ob = new_object(context, character_catalog.SPECIES[self.species][0], t)
        s = ob.body_spheres
        s.symmetry = t.is_symmetric()
        only_spheres(ob, 'PIECES' if self.pieces else 'FUSED')
        s.show_skin = True
        return {'FINISHED'}


class BS_OT_surprise(bpy.types.Operator):
    """Combina especie, cuerpo y exageración al azar. Púlsalo varias veces"""
    bl_idname = "body_spheres.surprise"
    bl_label = "Sorpréndeme"

    def execute(self, context):
        return bpy.ops.body_spheres.character(**character_catalog.random_choice(random.Random()))


CLASSES = (BS_OT_new, BS_OT_figure, BS_OT_only_spheres, BS_OT_hero, BS_OT_character,
           BS_OT_surprise)
