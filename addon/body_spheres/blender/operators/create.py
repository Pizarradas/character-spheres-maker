# SPDX-License-Identifier: MIT
"""Crear figuras nuevas."""
import random

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty

from ...anatomy import poses, proportions
from ...anatomy import volumes as volume_layer
from ...catalog import characters as character_catalog
from ...catalog import humanoid, mannequins, structures, zspheres
from ...catalog.animals import ANIMALS
from ...core import tree
from ..figure import commit, load_tree, new_object, set_type, to_object_mode
from .base import TYPE_ITEMS, Base


def only_spheres(ob):
    """Acabado de las figuras hechas solo con esferas."""
    s = ob.body_spheres
    s.pure = True
    s.join = 'ADAPTIVE'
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


class BS_OT_zsphere(bpy.types.Operator):
    """Figura construida solo con esferas y sus enlaces, sin formas achatadas ni volúmenes"""
    bl_idname = "body_spheres.zsphere"
    bl_label = "Figura de esferas"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Figura", items=[(k, *v) for k, v in zspheres.FIGURES.items()])
    height: FloatProperty(name="Altura", default=1.75, min=0.05, unit='LENGTH')
    pose: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])

    def execute(self, context):
        to_object_mode(context)
        t = zspheres.figure(self.kind)
        lo, hi = t.bounds()
        proportions.scale_all(t, self.height / (hi[2] - lo[2]))
        if self.pose != 'A':
            poses.pose(t, self.pose)
        ob = only_spheres(new_object(context, zspheres.FIGURES[self.kind][0], t))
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


class BS_OT_humanoid(bpy.types.Operator):
    """Crea una figura completa que luego puedes cambiar a tu gusto"""
    bl_idname = "body_spheres.humanoid"
    bl_label = "Figura humana"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Tipo", items=TYPE_ITEMS)
    height: FloatProperty(name="Altura", default=1.75, min=0.05, unit='LENGTH')
    hand: EnumProperty(name="Manos", items=[
        ('4', "5 dedos", ""), ('3', "4 dedos (cartoon)", ""), ('0', "Manopla", "")])
    muscles: BoolProperty(name="Musculatura", default=False,
                          description="Añade volúmenes de los músculos principales")

    def execute(self, context):
        to_object_mode(context)
        ob = new_object(context, "Cuerpo", humanoid.humanoid(int(self.hand)))
        t = load_tree(ob)
        if self.muscles:
            volume_layer.add_muscles(t)
        set_type(ob, t, self.kind)
        lo, hi = t.bounds()
        proportions.scale_all(t, self.height / (hi[2] - lo[2]))
        t.C[:, 2] -= t.bounds()[0][2]
        commit(ob, t)
        return {'FINISHED'}


SPECIES_ITEMS = [(k, v[0], "") for k, v in character_catalog.SPECIES.items()]


SHAPE_ITEMS = [('AUTO', "La de la especie", "Forma pensada para esa especie")] + [
    (k, v[0], v[1]) for k, v in character_catalog.BODIES.items()]


class BS_OT_hero(bpy.types.Operator):
    """Figura de maniquí con perfiles muy diseñados, lista para esculpir encima"""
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
        s.join = 'CUT'
        s.show_skin = True
        return {'FINISHED'}


class BS_OT_structure(bpy.types.Operator):
    """Cuerpo en dos capas: una esfera por articulación y los volúmenes encima.
Es la base más cómoda para posar"""
    bl_idname = "body_spheres.structure"
    bl_label = "Cuerpo estructurado"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Cuerpo", items=[
        (k, v['name'], v['about']) for k, v in structures.STRUCTURES.items()])
    volumes: BoolProperty(name="Volúmenes", default=True,
                          description="Añade la capa de músculos sobre la estructura")
    height: FloatProperty(name="Altura", default=1.75, min=0.05, unit='LENGTH')
    pose: EnumProperty(name="Pose", items=[(k, v[0], v[1]) for k, v in poses.POSES.items()])

    def execute(self, context):
        to_object_mode(context)
        t = structures.structured(self.kind, self.volumes)
        lo, hi = t.bounds()
        proportions.scale_all(t, self.height / (hi[2] - lo[2]))
        if self.pose != 'A':
            poses.pose(t, self.pose)
        ob = new_object(context, structures.STRUCTURES[self.kind]['name'], t)
        s = ob.body_spheres
        s.symmetry = t.is_symmetric()
        s.resolution = 220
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
                         description="Masas separadas y solapadas, como un maniquí")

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
        s.join = 'PIECES' if self.pieces else 'FUSED'
        s.show_skin = True
        return {'FINISHED'}


class BS_OT_surprise(bpy.types.Operator):
    """Combina especie, cuerpo y exageración al azar. Púlsalo varias veces"""
    bl_idname = "body_spheres.surprise"
    bl_label = "Sorpréndeme"

    def execute(self, context):
        return bpy.ops.body_spheres.character(**character_catalog.random_choice(random.Random()))


class BS_OT_animal(bpy.types.Operator):
    """Crea un animal que luego puedes cambiar a tu gusto"""
    bl_idname = "body_spheres.animal"
    bl_label = "Animal"
    bl_options = {'REGISTER', 'UNDO'}

    kind: EnumProperty(name="Animal", items=[(k, v[0], v[1]) for k, v in ANIMALS.items()])
    size: FloatProperty(name="Tamaño", default=1, min=0.01, soft_max=5,
                        description="Multiplica el tamaño del animal")

    def execute(self, context):
        to_object_mode(context)
        name, _, make = ANIMALS[self.kind]
        t = make()
        proportions.scale_all(t, self.size)
        t.C[:, 2] -= t.bounds()[0][2]
        new_object(context, name, t)
        return {'FINISHED'}


CLASSES = (BS_OT_new, BS_OT_zsphere, BS_OT_only_spheres, BS_OT_humanoid,
           BS_OT_hero, BS_OT_structure, BS_OT_character,
           BS_OT_surprise, BS_OT_animal)
