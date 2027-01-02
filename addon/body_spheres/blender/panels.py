# SPDX-License-Identifier: MIT
"""Panel de la barra lateral."""
import json

import bpy

from ..anatomy import labels, proportions
from ..core.review import ADVICE
from .editor import SHAPING, tool_help
from .figure import head_active, is_spheres
from .library import library
from .properties import TOOLS
from .transfer import is_linked, meshes_of

BUILTIN = [("Manos", (('hand5', "5 dedos"), ('hand4', "4 dedos"), ('mitten', "Manopla"))),
           ("Mano articulada", (('hand_thin', "Fina"), ('hand_wide', "Ancha"))),
           ("Pie con dedos", (('foot_flat', "Apoyado"), ('foot_tip', "De puntillas"))),
           ("Cuerpo", (('head', "Cabeza"), ('foot', "Pie"), ('tail', "Cola"))),
           ("Extras", (('ears', "Orejas"), ('cat', "De gato"), ('horns', "Cuernos")))]


class Side:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Body Spheres"


class Child(Side):
    bl_parent_id = "BS_PT_panel"
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return is_spheres(context.object) and context.mode == 'OBJECT'


def new_buttons(lay):
    col = lay.column(align=True)
    col.scale_y = 1.4
    col.operator_menu_enum("body_spheres.figure", "kind", icon='META_BALL')
    col.operator("body_spheres.new", icon='SPHERE')
    col.operator_menu_enum("body_spheres.hero", "kind", icon='USER')
    row = col.row(align=True)
    row.operator_menu_enum("body_spheres.character", "species", icon='MONKEY')
    row.operator("body_spheres.surprise", text="", icon='FILE_REFRESH')
    for f, name, kind, _ in library():
        if kind == 'figure':
            row = lay.row(align=True)
            row.operator("body_spheres.figure_add", text=name, icon='USER').name = f
            row.operator("body_spheres.library_delete", text="", icon='X').name = f


class BS_PT_panel(Side, bpy.types.Panel):
    bl_label = "Body Spheres"
    bl_idname = "BS_PT_panel"

    def draw(self, context):
        lay = self.layout
        ob = context.object
        if not is_spheres(ob):
            if is_linked(ob) and context.mode == 'OBJECT':
                box = lay.box()
                box.label(text=f"Malla de {ob.body_spheres.source.name}", icon='MESH_DATA')
                col = box.column(align=True)
                col.scale_y = 1.3
                col.operator("body_spheres.to_spheres", icon='LOOP_BACK')
                col.operator("body_spheres.update_mesh", icon='FILE_REFRESH').target = ob.name
            lay.label(text="¿Con qué empezamos?")
            new_buttons(lay)
            return
        if context.mode != 'OBJECT':
            box = lay.box()
            box.alert = True
            box.label(text="Estás editando la vista previa", icon='ERROR')
            box.label(text="Si tocas las esferas, se perderá.")
            box.operator("body_spheres.keep", icon='CHECKMARK')
            return
        s = ob.body_spheres
        w = context.window_manager.body_spheres

        row = lay.row(align=True)
        row.scale_y = 1.3
        row.prop(s, "show_skin", text="Esferas", icon='META_CAPSULE', toggle=1,
                 invert_checkbox=True)
        row.prop(s, "show_skin", text="Piel", icon='OUTLINER_OB_MESH', toggle=1)

        if s.show_skin:
            row = lay.row(align=True)
            row.prop(s, "join", text="")
            row.prop(s, "show_groups", text="", icon='COLOR', toggle=1)

            if s.join == 'ADAPTIVE':
                col = lay.column(align=True)
                col.prop(s, "density")
                col.prop(s, "spans")
                col.prop(s, "web")

        if w.editing == ob.name:
            box = lay.box()
            col = box.column(align=True)
            col.scale_y = 1.2
            for key, *_ in TOOLS:
                if not (s.pure and key in SHAPING):
                    col.prop_enum(w, "tool", key, text=tool_help(key, s.pure)[0])
            col = box.column(align=True)
            col.scale_y = 0.85
            for line in tool_help(w.tool, s.pure)[1]:
                col.label(text=line)
            row = box.row(align=True)
            row.prop(w, "help", icon='QUESTION')
            col = box.column()
            col.scale_y = 1.3
            col.operator("body_spheres.finish", icon='CHECKMARK')
        else:
            col = lay.column()
            col.scale_y = 1.7
            col.operator_context = 'INVOKE_REGION_WIN'
            col.operator("body_spheres.edit", icon='RESTRICT_SELECT_OFF')
        row = lay.row(align=True)
        row.prop(s, "symmetry", icon='MOD_MIRROR', toggle=1)
        row.operator_menu_enum("body_spheres.symmetrize", "side", text="Igualar lados")
        if not s.pure:
            lay.operator("body_spheres.only_spheres", icon='META_BALL')
        row = lay.row(align=True)
        row.prop(s, "guide", text="Cabezas", icon='CON_SIZELIMIT', toggle=1)
        row.operator("body_spheres.silhouette", icon='GHOST_ENABLED', depress=w.silhouette)


class BS_PT_sphere(Child, bpy.types.Panel):
    bl_label = "Esfera elegida"
    bl_options = set()

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        if not 0 <= s.active < len(s.nodes):
            lay.label(text="Haz clic en una esfera", icon='INFO')
            return
        n = s.nodes[s.active]
        name = labels.LABELS.get(n.tag, "Esfera")
        if n.volume:
            name = f"{n.label or ('Cuenca' if s.pure else 'Volumen')} ({name.lower()})"
        row = lay.row()
        row.label(text=name, icon='SPHERECURVE' if n.volume else 'SPHERE')
        row.operator("body_spheres.delete", text="", icon='TRASH')
        if n.volume and not s.pure:
            lay.row(align=True).prop(s, "sel_sign", expand=True)
        lay.use_property_split = True
        lay.use_property_decorate = False
        lay.prop(s, "sel_size")
        if not s.pure:
            col = lay.column(align=True)
            for k, axis in enumerate(("Ancho", "Fondo", "Largo")):
                col.prop(s, "sel_shape", index=k, text=axis)
            lay.operator("body_spheres.round", icon='SPHERE')
        lay.column(align=True).prop(s, "sel_pos")
        if not n.volume:
            lay.operator("body_spheres.support", icon='CONSTRAINT_BONE')
            if s.pure:
                lay.operator("body_spheres.volume_add", text="Abrir cuenca", icon='REMOVE').sign = 'CARVE'
            if sum(k.parent == s.active and not k.volume for k in s.nodes) > 1:
                lay.prop(s, "sel_fold", slider=True)
            lay.prop(s, "sel_tag")
            if s.join == 'CUT':
                lay.row().prop(s, "sel_cut", expand=True)
                lay.prop(s, "sel_arch")


class BS_PT_review(Child, bpy.types.Panel):
    bl_label = "Revisar"

    def draw(self, context):
        lay = self.layout
        ob = context.object
        s = ob.body_spheres
        lay.operator("body_spheres.review", icon='VIEWZOOM')
        if s.active < 0:
            lay.operator("body_spheres.support", text="Reforzar codos y rodillas", icon='CONSTRAINT_BONE')
        data = context.window_manager.body_spheres.review
        name, rev, found = json.loads(data) if data else ("", -1, [])
        if name != ob.name:
            return
        if rev != s.rev:
            lay.label(text="La figura ha cambiado: revísala otra vez", icon='INFO')
            return
        if not found:
            lay.label(text="Todo en orden", icon='CHECKMARK')
        for i, key in found[:12]:
            what, fix = ADVICE[key]
            col = lay.column(align=True)
            col.operator("body_spheres.select", text=what, icon='ERROR', depress=i == s.active).index = i
            if i == s.active:
                col.label(text=fix)
        if len(found) > 12:
            lay.label(text=f"y {len(found) - 12} más")


class BS_PT_proportions(Child, bpy.types.Panel):
    bl_label = "Proporciones y pose"

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        if not any(n.tag for n in s.nodes):
            lay.label(text="Asigna partes a tus esferas", icon='INFO')
            lay.label(text="en «Esfera elegida» para usarlo.")
            return
        col = lay.column(align=True)
        col.operator_menu_enum("body_spheres.set_type", "kind", text="Tipo de cuerpo",
                               icon='COMMUNITY')
        col.operator_menu_enum("body_spheres.pose", "kind", icon='ARMATURE_DATA')
        lay.use_property_split = True
        lay.use_property_decorate = False
        col = lay.column(align=True)
        for key, *_ in proportions.PROPS:
            if key in ('hands', 'shoulders', 'legs'):
                col.separator(factor=.6)
            if key == 'trunk':
                col.separator()
                col.label(text="Grosor")
            col.prop(s, "p_" + key, slider=True,
                     **{'trunk': {'text': "Tronco"}, 'limbs': {'text': "Extremidades"}}.get(key, {}))


class BS_PT_parts(Child, bpy.types.Panel):
    bl_label = "Piezas"

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        ok = 0 <= s.active < len(s.nodes)
        name = labels.LABELS.get(s.nodes[s.active].tag, "Esfera") if ok else ""
        lay.label(text=f"Destino: {name} (esfera elegida)" if ok
                  else "Destino: automático", icon='PIVOT_CURSOR')
        if s.pure:
            lay.operator("body_spheres.volume_set", text="Cuencas de ojos y boca",
                         icon='HIDE_OFF').kind = 'FACE'
        for title, items in BUILTIN:
            col = lay.column(align=True)
            col.label(text=title)
            row = col.row(align=True)
            for key, text in items:
                row.operator("body_spheres.part_add", text=text).name = key
        lay.separator()
        lay.label(text="Mi biblioteca")
        mine = [x for x in library() if x[2] == 'part']
        col = lay.column(align=True)
        for f, name, _, _ in mine:
            row = col.row(align=True)
            row.operator("body_spheres.part_add", text=name).name = f
            row.operator("body_spheres.library_delete", text="", icon='X').name = f
        if not mine:
            col.label(text="Aún no has guardado piezas")
        col = lay.column(align=True)
        r = col.row(align=True)
        r.enabled = ok
        r.operator("body_spheres.save", text="Guardar rama elegida", icon='FILE_TICK').what = 'PART'
        col.operator("body_spheres.save", text="Guardar figura entera",
                     icon='FILE_TICK').what = 'FIGURE'


class BS_PT_volumes(Child, bpy.types.Panel):
    bl_label = "Volúmenes"

    @classmethod
    def poll(cls, context):
        return super().poll(context) and not context.object.body_spheres.pure

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        row = lay.row(align=True)
        row.scale_y = 1.2
        row.operator("body_spheres.volume_set", text="Musculatura",
                     icon='MOD_CLOTH').kind = 'MUSCLES'
        row.operator("body_spheres.volume_set", text="Rostro", icon='USER').kind = 'FACE'
        ok = 0 <= s.active < len(s.nodes)
        col = lay.column(align=True)
        col.label(text="En la esfera elegida" if ok else "Elige una esfera para añadir uno")
        row = col.row(align=True)
        row.enabled = ok
        row.operator("body_spheres.volume_add", text="Abultar", icon='ADD').sign = 'ADD'
        row.operator("body_spheres.volume_add", text="Hundir", icon='REMOVE').sign = 'CARVE'
        vols = [i for i, n in enumerate(s.nodes) if n.volume]
        if not vols:
            return
        lay.prop(s, "vol_amount", slider=True)
        if ok:
            n = s.nodes[s.active]
            tag = n.tag
            near = [i for i in vols if s.nodes[i].tag == tag
                    and not (s.symmetry and -1 < s.nodes[i].mirror < i)]
            if near:
                col = lay.column(align=True)
                col.label(text=f"Volúmenes en {labels.LABELS.get(tag, 'esta zona').lower()}")
                for i in near:
                    v = s.nodes[i]
                    col.operator("body_spheres.select", depress=i == s.active,
                                 text=v.label or ("Volumen" if v.volume > 0 else "Hundido"),
                                 icon={-1: 'REMOVE', 2: 'MESH_UVSPHERE'}.get(v.volume, 'ADD')
                                 ).index = i
        lay.operator("body_spheres.volume_clear", icon='TRASH')


class BS_PT_head(Child, bpy.types.Panel):
    bl_label = "Mi cabeza"

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        if s.head_on and not head_active(context.object):
            lay.label(text="Tu cabeza ya no está en la escena", icon='ERROR')
            lay.operator("body_spheres.head_release", icon='LOOP_BACK')
            return
        row = lay.row()
        row.enabled = not s.head_on
        row.prop(s, "head_object", text="")
        col = lay.column(align=True)
        col.enabled = s.head_object is not None
        col.operator("body_spheres.head_fit", text="Recolocar cabeza" if s.head_on
                     else "Colocar cabeza", icon='SNAP_ON').move = True
        if s.head_on:
            col.operator("body_spheres.head_fit", text="Adaptar solo el cuello",
                         icon='MOD_SIMPLEDEFORM').move = False
            col.operator("body_spheres.head_release", icon='LOOP_BACK')
            col = lay.column(align=True)
            col.scale_y = .85
            col.label(text="¿La has movido a mano? Pulsa")
            col.label(text="«Adaptar solo el cuello».")


class BS_PT_skin(Child, bpy.types.Panel):
    bl_label = "Acabado de la piel"

    def draw(self, context):
        lay = self.layout
        s = context.object.body_spheres
        lay.use_property_split = True
        lay.use_property_decorate = False
        if s.join == 'ADAPTIVE':
            col = lay.column(align=True)
            col.prop(s, "density")
            col.prop(s, "spans")
            col.prop(s, "web")
            return
        col = lay.column(align=True)
        col.prop(s, "resolution")
        col.prop(s, "blend")
        col.prop(s, "curve")
        col.prop(s, "smooth")
        if s.join == 'CUT':
            col.prop(s, "gap")


class BS_PT_convert(Child, bpy.types.Panel):
    bl_label = "Pasar a malla"
    bl_options = set()

    def draw(self, context):
        col = self.layout.column(align=True)
        col.scale_y = 1.3
        s = context.object.body_spheres
        for armature, text, icon in ((False, "Crear malla", 'MESH_DATA'),
                                     (True, "Crear malla con esqueleto", 'ARMATURE_DATA')):
            op = col.operator("body_spheres.convert", text=text, icon=icon)
            op.armature, op.levels = armature, False
        if s.join == 'ADAPTIVE' and s.density > 1:
            op = col.operator("body_spheres.convert", text="Crear malla con niveles", icon='MOD_MULTIRES')
            op.armature, op.levels = False, True
        made = meshes_of(context.object)
        if made:
            col = self.layout.column(align=True)
            col.label(text="Conservar lo pintado y esculpido")
            for ob in made[:5]:
                col.operator("body_spheres.update_mesh", text=f"Actualizar {ob.name}",
                             icon='FILE_REFRESH').target = ob.name


class BS_PT_more(Child, bpy.types.Panel):
    bl_label = "Otra figura"

    def draw(self, context):
        new_buttons(self.layout)


def menu(self, context):
    self.layout.separator()
    self.layout.operator_menu_enum("body_spheres.figure", "kind", icon='META_BALL',
                                   text="Body Spheres: figura de esferas")
    self.layout.operator_menu_enum("body_spheres.character", "species", icon='MONKEY',
                                   text="Body Spheres: personaje estilizado")
    self.layout.operator_menu_enum("body_spheres.hero", "kind", icon='USER',
                                   text="Body Spheres: maniquí")
    self.layout.operator("body_spheres.new", icon='SPHERE',
                         text="Body Spheres: esfera suelta")


CLASSES = (BS_PT_panel, BS_PT_sphere, BS_PT_review, BS_PT_proportions, BS_PT_parts, BS_PT_volumes,
           BS_PT_head, BS_PT_skin, BS_PT_convert, BS_PT_more)
