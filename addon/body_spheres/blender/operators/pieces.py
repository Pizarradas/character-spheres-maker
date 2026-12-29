# SPDX-License-Identifier: MIT
"""Piezas y biblioteca."""
import json
import os
import re

import bpy
from bpy.props import EnumProperty, StringProperty

from ...anatomy import attach, labels, proportions, storage
from ...catalog import pieces as piece_catalog
from ..figure import commit, get_props, load_tree, new_object, put_props, to_object_mode
from ..library import library, library_dir
from .base import Base


def default_target(t, active, tag):
    """Esfera elegida o, si no hay, el sitio natural de la pieza."""
    if 0 <= active < len(t):
        return t.host(active)
    want = {'ear': 'head', 'horn': 'head', 'tail': 'torso', 'head': 'neck',
            'hand': 'arm', 'foot': 'leg'}.get(tag)
    if tag in t.T:
        return t.T.index(tag)
    if want in ('neck', 'arm', 'leg') and want in t.T:
        # el extremo de la cadena
        i = t.T.index(want)
        while True:
            nxt = [c for c in t.children(i) if t.T[c] == want]
            if not nxt:
                return i
            i = nxt[0]
    return t.T.index(want) if want in t.T else -1


class BS_OT_part_add(Base, bpy.types.Operator):
    """Coloca la pieza en la esfera elegida. Si ya hay una igual, la sustituye"""
    bl_idname = "body_spheres.part_add"
    bl_label = "Colocar pieza"

    name: StringProperty(options={'HIDDEN'})

    def execute(self, context):
        ob = context.object
        s = ob.body_spheres
        builtin = piece_catalog.builtin()
        if self.name in builtin:
            part = builtin[self.name][1]
        else:
            try:
                part = storage.read_file(os.path.join(library_dir(), os.path.basename(self.name)))
            except (OSError, ValueError, KeyError) as e:
                self.report({'ERROR'}, f"No se pudo leer la pieza: {e}")
                return {'CANCELLED'}
        t = load_tree(ob)
        i = default_target(t, s.active, part.get('tag', ''))
        if i < 0:
            self.report({'WARNING'}, "Elige antes la esfera donde quieres ponerla")
            return {'CANCELLED'}
        a = attach.attach(t, i, part, s.symmetry)
        if s.pure:
            if a >= 0:
                a -= int((t.V[:a] > 0).sum())
            t = t.only_spheres(sockets=True)
        s.active = a
        commit(ob, t)
        s.active = a
        return {'FINISHED'}


# acabado de la piel que se guarda con la figura
LOOK = ('pure', 'density', 'spans', 'web', 'curve', 'smooth', 'blend', 'gap', 'resolution',
        'join', 'show_skin')


class BS_OT_save(Base, bpy.types.Operator):
    """Guarda en tu biblioteca para usarlo en cualquier otro archivo"""
    bl_idname = "body_spheres.save"
    bl_label = "Guardar en la biblioteca"
    bl_options = {'REGISTER'}

    what: EnumProperty(items=[('PART', "Pieza", ""), ('FIGURE', "Figura", "")],
                       options={'HIDDEN'})
    name: StringProperty(name="Nombre")

    def invoke(self, context, event):
        ob = context.object
        s = ob.body_spheres
        if self.what == 'PART':
            t = load_tree(ob)
            if not (0 <= s.active < len(t)) or t.P[s.active] < 0:
                self.report({'WARNING'}, "Elige la esfera donde empieza la pieza (no la raíz)")
                return {'CANCELLED'}
            if t.V[s.active]:
                self.report({'WARNING'}, "Elige una esfera, no un volumen")
                return {'CANCELLED'}
            self.name = labels.LABELS.get(t.T[s.active], "Pieza")
        else:
            self.name = ob.name
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        ob = context.object
        t = load_tree(ob)
        name = self.name.strip() or "Pieza"
        if self.what == 'PART':
            i = ob.body_spheres.active
            if not (0 <= i < len(t)) or t.P[i] < 0 or t.V[i]:
                return {'CANCELLED'}
            d = attach.extract(t, i)
        else:
            d = storage.figure_to_dict(t, get_props(ob))
            d['look'] = {k: getattr(ob.body_spheres, k) for k in LOOK}
        d['name'] = name
        folder = library_dir(create=True)
        base = re.sub(r'[^\w\- ]', '_', name)
        path, n = os.path.join(folder, base + ".json"), 2
        while os.path.exists(path):
            path = os.path.join(folder, f"{base} {n}.json")
            d['name'] = f"{name} {n}"
            n += 1
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
        library(refresh=True)
        self.report({'INFO'}, f"Guardado: {d['name']}")
        return {'FINISHED'}


class BS_OT_figure_add(bpy.types.Operator):
    """Añade a la escena una figura guardada"""
    bl_idname = "body_spheres.figure_add"
    bl_label = "Añadir figura guardada"
    bl_options = {'REGISTER', 'UNDO'}

    name: StringProperty(options={'HIDDEN'})

    def execute(self, context):
        try:
            d = storage.read_file(os.path.join(library_dir(), os.path.basename(self.name)))
        except (OSError, ValueError, KeyError) as e:
            self.report({'ERROR'}, f"No se pudo leer la figura: {e}")
            return {'CANCELLED'}
        to_object_mode(context)
        ob = new_object(context, d.get('name', "Cuerpo"), storage.dict_to_figure(d))
        if len(d.get('props', ())) >= len(proportions.PROPS):
            put_props(ob, d['props'])
        look = d.get('look')
        for k in LOOK:
            if isinstance(look, dict) and k in look:
                try:
                    setattr(ob.body_spheres, k, look[k])
                except (TypeError, ValueError):
                    pass        # valor de otra versión: se queda el de serie
        return {'FINISHED'}


class BS_OT_library_delete(bpy.types.Operator):
    """Borra este elemento de tu biblioteca. Las figuras que lo usan no cambian"""
    bl_idname = "body_spheres.library_delete"
    bl_label = "¿Borrar de la biblioteca?"

    name: StringProperty(options={'HIDDEN'})

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        try:
            os.remove(os.path.join(library_dir(), os.path.basename(self.name)))
        except OSError as e:
            self.report({'ERROR'}, str(e))
        library(refresh=True)
        return {'FINISHED'}


CLASSES = (BS_OT_part_add, BS_OT_save, BS_OT_figure_add, BS_OT_library_delete)
