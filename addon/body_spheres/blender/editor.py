# SPDX-License-Identifier: MIT
"""Edición directa en la vista."""
import math

import blf
import bpy
import gpu
import numpy as np
from bpy_extras import view3d_utils as v3d
from gpu_extras.batch import batch_for_shader
from mathutils import Matrix, Vector

from ..anatomy import labels, skeleton
from ..core.rotation import qmat
from .figure import commit, get_props, head_active, is_spheres, load_tree, put_props, rebuild, visible_tree

KEYMAP = {'Q': 'ADD', 'G': 'MOVE', 'S': 'SCALE', 'F': 'SHAPE', 'R': 'ROTATE',
          'V': 'VOLUME'}


# herramientas que no existen en las figuras de solo esferas
SHAPING = ('SHAPE',)


NAMES = {'ADD': "Añadir", 'MOVE': "Mover", 'SCALE': "Tamaño", 'SHAPE': "Forma",
         'ROTATE': "Rotar", 'VOLUME': "Volumen"}


HELP = {
    'ADD': ("Arrastra desde una esfera: saca otra", "Clic o arrastre en un tramo: inserta una",
            "Mayús: del mismo tamaño · Rueda: tamaño"),
    'MOVE': ("Arrastra una esfera: solo ella", "Arrastra un tramo: toda la rama"),
    'SCALE': ("Arrastra a los lados", "Esfera: solo ella · Tramo: la rama"),
    'SHAPE': ("Arrastra a los lados: ancho", "Arrastra arriba o abajo: alto",
              "Gira la vista para achatar el fondo"),
    'ROTATE': ("Arrastra cualquier parte: gira desde", "su articulación",
               "Ctrl + arrastrar: desde esa esfera",
               "Mayús + arrastrar: sobre su propio eje"),
    'VOLUME': ("Arrastra sobre la figura: abulta", "Ctrl + arrastrar: hunde",
               "Cuanto más arrastras, más grande"),
}


# en las figuras de solo esferas, Volumen solo hunde
SOCKET = ("Arrastra sobre la figura: abre una cuenca", "Para ojos, boca u orificios",
          "Cuanto más arrastras, más grande")


def tool_help(tool, pure):
    """Nombre y ayuda de una herramienta según el tipo de figura."""
    if pure and tool == 'VOLUME':
        return "Cuenca", SOCKET
    return NAMES[tool], HELP[tool]


COMMON = (("Q G S F R V", "cambiar de herramienta"), ("Clic", "elegir esfera"),
          ("A", "ver esferas o piel"), ("X", "simetría"),
          ("Alt + clic", "borrar esfera o volumen"), ("Supr", "borrar rama"),
          ("Ctrl + Z", "deshacer"), ("H", "ocultar esta ayuda"), ("Esc", "terminar"))


# Dibujos de las ediciones abiertas. Se guardan fuera del operador porque Blender
# lo destruye al abrir otro archivo o desactivar el complemento.
_handles = []


def _remove_handles(handles):
    for h in handles:
        if h in _handles:
            _handles.remove(h)
            bpy.types.SpaceView3D.draw_handler_remove(h, 'WINDOW')


def clear_handles():
    """Quita de la vista lo que haya dejado cualquier edición abierta."""
    _remove_handles(list(_handles))


class BS_OT_finish(bpy.types.Operator):
    """Termina la edición de esferas (Esc)"""
    bl_idname = "body_spheres.finish"
    bl_label = "Terminar"

    def execute(self, context):
        context.window_manager.body_spheres.editing = ""
        return {'FINISHED'}


class BS_OT_edit(bpy.types.Operator):
    """Cambia la figura arrastrando directamente en la vista"""
    bl_idname = "body_spheres.edit"
    bl_label = "Editar esferas"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return is_spheres(context.object) and context.mode == 'OBJECT'

    def invoke(self, context, event):
        if context.area is None or context.area.type != 'VIEW_3D':
            self.report({'WARNING'}, "Ejecútalo desde la vista 3D")
            return {'CANCELLED'}
        self.ob_name = context.object.name
        self.w = context.window_manager.body_spheres
        if self.w.editing == self.ob_name:
            return {'CANCELLED'}
        self.w.editing = self.ob_name
        if context.object.body_spheres.pure and self.w.tool in SHAPING:
            self.w.tool = 'ADD'
        self.tree = load_tree(context.object)
        self.rev = context.object.body_spheres.rev
        self.undo, self.redo = [], []
        self.state = (self.tree.copy(), get_props(context.object))
        self.hover = None
        self.drag = None
        self.msg = ""
        self.area = context.area
        self.space = context.space_data
        self._handle = bpy.types.SpaceView3D.draw_handler_add(
            self._draw, (), 'WINDOW', 'POST_VIEW')
        self._handle2 = bpy.types.SpaceView3D.draw_handler_add(
            self._draw_help, (), 'WINDOW', 'POST_PIXEL')
        _handles.extend((self._handle, self._handle2))
        context.window_manager.modal_handler_add(self)
        self._header(context)
        return {'RUNNING_MODAL'}

    # -- utilidades
    def _object(self):
        ob = bpy.data.objects.get(self.ob_name)
        return ob if is_spheres(ob) else None

    def cancel(self, context):
        """Blender cierra la edición por su cuenta: otro archivo, ventana cerrada…"""
        self._finish(context)

    def _finish(self, context):
        _remove_handles((self._handle, self._handle2))
        w = context.window_manager.body_spheres
        if w.editing == self.ob_name:
            w.editing = ""
        try:
            self.area.header_text_set(None)
            self.area.tag_redraw()
        except ReferenceError:
            pass
        return {'FINISHED'}

    @property
    def tool(self):
        return bpy.context.window_manager.body_spheres.tool

    def _header(self, context):
        self.area.header_text_set(self.msg or None)
        self.area.tag_redraw()

    def _sync(self, ob):
        """Recoge lo cambiado desde el panel mientras se edita."""
        if ob.body_spheres.rev != self.rev:
            self.undo.append(self.state)
            del self.undo[:-100]
            self.redo.clear()
            self.tree = load_tree(ob)
            self.rev = ob.body_spheres.rev
            self.state = (self.tree.copy(), get_props(ob))
            self.hover = None

    def _pick(self, ob, region, rv, xy):
        t = self.tree
        if head_active(ob):      # las esferas de la cabeza no se ven
            hidden = {k for i in range(len(t)) if t.T[i] == 'head' and t.P[i] >= 0
                      for k in t.branch(i)}
            keep = [k for k in range(len(t)) if k not in hidden]
            hit = visible_tree(ob, t).pick(*self._ray(ob, region, rv, xy), ob.body_spheres.pure)
            return hit and (hit[0], keep[hit[1]], hit[2])
        return t.pick(*self._ray(ob, region, rv, xy), ob.body_spheres.pure)

    def _region(self, event):
        """Región principal bajo el ratón; None si está sobre un panel."""
        main = None
        for r in self.area.regions:
            inside = (r.x <= event.mouse_x < r.x + r.width
                      and r.y <= event.mouse_y < r.y + r.height)
            if not inside or r.width <= 1 or r.height <= 1:
                continue
            if r.type == 'WINDOW':
                # En vista cuádruple hay varias regiones WINDOW
                main = r
            elif r.type != 'HUD':
                return None
        return main

    def _on_gizmo(self, context, event, region):
        """¿Está el ratón sobre los controles de giro y zoom de la vista?"""
        if not (self.space.show_gizmo and self.space.show_gizmo_navigate):
            return False
        k = context.preferences.system.ui_scale
        right, top = region.x + region.width, region.y + region.height
        for r in self.area.regions:
            if r.width <= 1 or r.height <= 1:
                continue
            if r.type == 'UI' and r.x > region.x + region.width / 2:
                right = min(right, r.x)
            elif r.type in {'HEADER', 'TOOL_HEADER'} and r.y > region.y + region.height / 2:
                top = min(top, r.y)
        return right - 100 * k <= event.mouse_x <= right and event.mouse_y >= top - 215 * k

    def _rv3d(self, region):
        quads = self.space.region_quadviews
        if len(quads):
            wins = [r for r in self.area.regions if r.type == 'WINDOW']
            i = next((k for k, r in enumerate(wins)
                      if r.as_pointer() == region.as_pointer()), 0)
            if i < len(quads):
                return quads[i]
        return self.space.region_3d

    def _ray(self, ob, region, rv, xy):
        d = v3d.region_2d_to_vector_3d(region, rv, xy)
        o = v3d.region_2d_to_origin_3d(region, rv, xy)
        inv = ob.matrix_world.inverted()
        return np.array(inv @ o), np.array((inv.to_3x3() @ d).normalized())

    def _at_depth(self, ob, region, rv, xy, local):
        """Punto local bajo el ratón a la profundidad de `local`."""
        w = v3d.region_2d_to_location_3d(region, rv, xy, ob.matrix_world @ Vector(local))
        return np.array(ob.matrix_world.inverted() @ w)

    def _commit(self, ob):
        """Guarda el árbol actual y apunta el paso para deshacer."""
        self.undo.append(self.state)
        del self.undo[:-100]
        self.redo.clear()
        self._store(ob)

    def _store(self, ob):
        commit(ob, self.tree)
        self.rev = ob.body_spheres.rev
        self.state = (self.tree.copy(), get_props(ob))

    # -- arrastre
    def _start(self, ob, region, rv, xy, hit, carve=False, shift=False):
        kind, i, t = hit
        o, d = self._ray(ob, region, rv, xy)
        p = o + d * t
        if self.tool == 'VOLUME' and ob.body_spheres.show_skin:
            ok, loc, _, _ = ob.ray_cast(Vector(o), Vector(d))
            if ok:
                p = np.array(loc)
        tr = self.tree
        link = kind == 'LINK'
        picked = i
        if self.tool == 'ROTATE' and not carve:
            i = skeleton.handle(tr, i)
        ref = tr.C[i]
        if link:
            a, b = tr.C[tr.P[i]], tr.C[i]
            ref = a + (b - a) * np.clip((p - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), .1, .9)
        self.drag = dict(
            i=i, picked=picked, link=link, xy=Vector(xy), region=region, rv=rv,
            start=tr.copy(), ref=p if self.tool == 'VOLUME' else ref.copy(),
            carve=carve, shift=shift, size=1.0, moved=False,
            grab=self._at_depth(ob, region, rv, xy, p if self.tool == 'VOLUME' else ref))

    def _apply(self, ob, xy):
        g = self.drag
        i, link, region, rv = g['i'], g['link'], g['region'], g['rv']
        sym = ob.body_spheres.symmetry
        t = g['start'].copy()
        now = self._at_depth(ob, region, rv, xy, g['ref'])
        delta = now - g['grab']
        self.msg = ""
        if self.tool == 'ADD':
            if link:
                p = t.P[i]
                f = np.linalg.norm(g['ref'] - t.C[p]) / max(np.linalg.norm(t.C[i] - t.C[p]), 1e-9)
                r = (t.R[p] * (1 - f) + t.R[i] * f) * g['size']
                self.hover = ('NODE', t.insert(i, g['ref'] + delta, r, sym))
            else:
                r = t.R[i] * (1 if g['shift'] else .8) * g['size']
                self.hover = ('NODE', t.add(i, now, r, sym))
        elif self.tool == 'MOVE':
            t.move(i, delta, sym, link)
        elif self.tool == 'VOLUME':
            h = t.host(i)
            r = max(float(np.linalg.norm(delta)), 1e-4)
            if ob.body_spheres.pure:
                self.hover = ('NODE', self._socket(t, h, g['ref'], r, sym))
                self.tree = t
                rebuild(ob, t, fast=True)
                return
            # medio enterrado: el centro queda algo por dentro de la superficie
            a, b = (t.C[t.P[h]], t.C[h]) if t.P[h] >= 0 else (t.C[h], t.C[h])
            f = np.clip((g['ref'] - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
            inward = a + (b - a) * f - g['ref']
            n = np.linalg.norm(inward)
            deep = min(r * .4, n) if not g['carve'] else 0
            co = g['ref'] + inward / max(n, 1e-9) * deep
            self.hover = ('NODE', t.add_volume(h, co, r, sym, -1 if g['carve'] else 1))
        elif self.tool == 'SCALE':
            t.scale(i, math.exp((xy[0] - g['xy'].x) * 0.008), sym, link)
        elif self.tool == 'SHAPE':
            t.set_shape(i, t.S[i], sym)     # orienta la que aún es redonda
            inv = (ob.matrix_world.to_3x3() @ Matrix(qmat(t.Q[i]).tolist())).transposed()
            right = inv @ (rv.view_rotation @ Vector((1, 0, 0)))
            up = inv @ (rv.view_rotation @ Vector((0, 1, 0)))
            h = max(range(3), key=lambda k: abs(right[k]))
            v = max((k for k in range(3) if k != h), key=lambda k: abs(up[k]))
            sh = t.S[i].copy()
            sh[h] *= math.exp((xy[0] - g['xy'].x) * 0.008)
            sh[v] *= math.exp((xy[1] - g['xy'].y) * 0.008)
            t.set_shape(i, sh, sym)
        elif self.tool == 'ROTATE':
            if t.P[i] < 0:
                self.msg = "La primera esfera no tiene articulación: gira el objeto entero al terminar"
            else:
                piv = v3d.location_3d_to_region_2d(
                    region, rv, ob.matrix_world @ Vector(t.C[t.P[i]]))
                if piv is not None:
                    u, w = g['xy'] - piv, Vector(xy) - piv
                    if u.length > 1 and w.length > 1:
                        ang = math.atan2(u.x * w.y - u.y * w.x, u.dot(w))
                        view = rv.view_rotation @ Vector((0, 0, 1))
                        ax = ob.matrix_world.inverted().to_3x3() @ view
                        if g['shift']:      # el sentido depende de por qué lado se mire
                            face = np.array(ax) @ (t.C[g['picked']] - t.C[t.P[i]])
                            done = t.twist(i, ang if face >= 0 else -ang, sym, g['picked'])
                        else:
                            done = t.rotate(i, ax, ang, sym)
                        if not done:
                            self.msg = ("Con simetría, el eje central solo gira en vista "
                                        "lateral. Pulsa X para desactivarla")
        self.tree = t
        rebuild(ob, t, fast=True)

    @staticmethod
    def _socket(t, h, ref, r, sym):
        """Cuenca en la esfera más cercana al punto, abierta hacia fuera."""
        if t.P[h] >= 0:
            h = min((h, int(t.P[h])), key=lambda k: np.linalg.norm(ref - t.C[k]) - t.R[k])
        d = ref - t.C[h]
        d = d / max(np.linalg.norm(d), 1e-9)
        r = min(r, .8 * t.R[h])
        return t.add_volume(h, t.C[h] + d * (t.R[h] - .35 * r), r, sym, -1)

    def _end(self, ob):
        g, self.drag = self.drag, None
        if g['moved']:
            made = (self.hover[1] if self.hover and self.tool in {'ADD', 'VOLUME'}
                    else g['picked'])
            self._commit(ob)
            ob.body_spheres.active = made
        else:
            self.tree = g['start']
            rebuild(ob, self.tree)

    # -- bucle
    def modal(self, context, event):
        try:
            alive = any(a == self.area for w in context.window_manager.windows
                        for a in w.screen.areas) and self.area.type == 'VIEW_3D'
        except ReferenceError:
            alive = False
        ob = self._object()
        if (not alive or ob is None or context.mode != 'OBJECT' or ob.hide_get()
                or context.window_manager.body_spheres.editing != self.ob_name):
            return self._finish(context)
        if event.type in {'TIMER', 'INBETWEEN_MOUSEMOVE'} or event.type.startswith('TIMER'):
            return {'PASS_THROUGH'}
        s = ob.body_spheres
        w = context.window_manager.body_spheres

        if self.drag:
            g = self.drag
            xy = (event.mouse_x - g['region'].x, event.mouse_y - g['region'].y)
            if event.type == 'MOUSEMOVE':
                if g['moved'] or (Vector(xy) - g['xy']).length > 4:
                    g['moved'] = True
                    self._apply(ob, xy)
            elif event.type in {'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
                g['size'] *= 1.08 if event.type == 'WHEELUPMOUSE' else 1 / 1.08
                if g['moved']:
                    self._apply(ob, xy)
            elif event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
                if not g['moved'] and g['link'] and self.tool == 'ADD':
                    g['moved'] = True       # un clic en el tramo lo convierte en esfera
                    self._apply(ob, tuple(g['xy']))
                if not g['moved']:
                    s.active = g['picked']  # un clic elige
                self._end(ob)
                self.hover = None
            elif event.type in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS':
                g['moved'] = False
                self._end(ob)
                self.hover = None
            self._header(context)
            return {'RUNNING_MODAL'}

        self._sync(ob)
        region = self._region(event)
        if region is None:
            if self.hover:
                self.hover = None
                self.area.tag_redraw()
            return {'PASS_THROUGH'}

        if (event.type in {'LEFTMOUSE', 'MOUSEMOVE'}
                and self._on_gizmo(context, event, region)):
            if self.hover:
                self.hover = None
                self.area.tag_redraw()
            return {'PASS_THROUGH'}

        rv = self._rv3d(region)
        xy = (event.mouse_x - region.x, event.mouse_y - region.y)
        if event.type in {'MOUSEMOVE', 'LEFTMOUSE', 'DEL'}:
            hit = self._pick(ob, region, rv, xy)
            new = hit[:2] if hit else None
            if new != self.hover:
                self.hover = new
                self.area.tag_redraw()
        if event.type == 'MOUSEMOVE':
            return {'PASS_THROUGH'}
        if event.value != 'PRESS':
            return {'PASS_THROUGH'}

        if event.type == 'LEFTMOUSE':
            self.msg = ""
            if hit is None:
                s.active = -1
            elif event.alt:
                self._delete(ob, hit, False)
            else:
                self._start(ob, region, rv, xy, hit, event.ctrl, event.shift)
        elif event.type == 'DEL':
            if hit:
                self._delete(ob, hit, True)
        elif event.type == 'Z' and (event.ctrl or event.oskey):
            a, b = (self.redo, self.undo) if event.shift else (self.undo, self.redo)
            if a:
                b.append(self.state)
                self.tree, props = a.pop()
                self.tree = self.tree.copy()
                put_props(ob, props)
                self.hover = None
                self._store(ob)
        elif event.ctrl or event.alt or event.oskey or event.shift:
            return {'PASS_THROUGH'}
        elif event.type in KEYMAP:
            if s.pure and KEYMAP[event.type] in SHAPING:
                self.msg = "Figura de solo esferas: añade una esfera hija en vez de achatar"
            else:
                w.tool = KEYMAP[event.type]
                self.msg = ""
        elif event.type == 'A':
            s.show_skin = not s.show_skin
        elif event.type == 'H':
            w.help = not w.help
        elif event.type == 'X':
            s.symmetry = not s.symmetry
            self.msg = ""
        elif event.type in {'ESC', 'RET', 'NUMPAD_ENTER'}:
            return self._finish(context)
        elif event.type in {'TAB', 'RIGHTMOUSE'}:
            pass        # evita entrar en Edición de malla sin querer
        else:
            return {'PASS_THROUGH'}
        self._header(context)
        return {'RUNNING_MODAL'}

    def _delete(self, ob, hit, branch):
        if self.tree.delete(hit[1], ob.body_spheres.symmetry, branch):
            ob.body_spheres.active = -1
            self._commit(ob)
        else:
            self.msg = "La primera esfera no se puede borrar"
        self.hover = None

    def _draw(self):
        ob = self._object()
        if ob is None or bpy.context.area != self.area:
            return
        t = self.tree
        a = ob.body_spheres.active
        if 0 <= a < len(t) and not self.drag:
            self._outline(ob, t, ('NODE', a), (1, 1, 1, .9), 2.0)
        if self.hover and self.hover[1] < len(t):
            self._outline(ob, t, self.hover, (1.0, 0.8, 0.1, 1.0), 2.5)

    def _outline(self, ob, t, what, color, width):
        kind, i = what
        rv = bpy.context.region_data
        ids = [i]
        if ob.body_spheres.symmetry and t.pair(i) >= 0:
            ids.append(t.pair(i))
        E = t.shapes()
        pts = []

        def circle(c, e):
            """Silueta del elipsoide vista desde la cámara."""
            m = ob.matrix_world.to_3x3() @ Matrix(e.tolist())
            c = ob.matrix_world @ Vector(c)
            view = (m.inverted() @ (rv.view_rotation @ Vector((0, 0, 1)))).normalized()
            u = view.orthogonal().normalized()
            v = view.cross(u)
            ring = [c + m @ (u * math.cos(a) + v * math.sin(a))
                    for a in (n * math.tau / 40 for n in range(41))]
            for a, b in zip(ring, ring[1:]):
                pts.extend((a, b))

        for n in ids:
            if kind == 'NODE' or t.P[n] < 0:
                circle(t.C[n], E[n] * 1.04)
            else:
                p = t.P[n]
                for f in (.3, .5, .7):
                    circle(t.C[p] * (1 - f) + t.C[n] * f, E[p] * (1 - f) + E[n] * f)
        sh = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        sh.bind()
        sh.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
        sh.uniform_float("lineWidth", width)
        sh.uniform_float("color", color)
        batch_for_shader(sh, 'LINES', {"pos": pts}).draw(sh)
        gpu.state.blend_set('NONE')

    def _draw_help(self):
        ctx = bpy.context
        w = ctx.window_manager.body_spheres
        ob = self._object()
        if ob is None or ctx.area != self.area:
            return
        k = ctx.preferences.system.ui_scale
        left = 20 * k
        for r in self.area.regions:
            if r.type == 'TOOLS' and r.width > 1:
                left += r.width
        # deja sitio al recuadro de la última operación, abajo a la izquierda
        hud = max((r.height for r in self.area.regions
                   if r.type == 'HUD' and r.width > 1), default=0)
        f, y = 0, 24 * k + hud
        blf.enable(f, blf.SHADOW)
        blf.shadow(f, 3, 0, 0, 0, .8)

        def text(x, s, size, color):
            blf.size(f, size * k)
            blf.color(f, *color)
            blf.position(f, x, y, 0)
            blf.draw(f, s)
        if w.help:
            for key, what in reversed(COMMON):
                text(left, key, 12, (1, .8, .2, 1))
                text(left + 84 * k, what, 12, (.9, .9, .9, 1))
                y += 17 * k
            y += 8 * k
            for line in reversed(tool_help(w.tool, ob.body_spheres.pure)[1]):
                text(left, line, 13, (1, 1, 1, 1))
                y += 18 * k
            y += 4 * k
        sym = "" if ob.body_spheres.symmetry else "  ·  sin simetría"
        name = ""
        if self.hover and self.hover[1] < len(self.tree):
            i = self.hover[1]
            name = labels.LABELS.get(self.tree.T[i], "")
            if self.tree.V[i]:
                name = self.tree.N[i] or ("Volumen" if self.tree.V[i] > 0 else "Hundido")
        title = tool_help(w.tool, ob.body_spheres.pure)[0]
        text(left, title + sym + (f"  ·  {name}" if name else ""), 18, (1, .8, .2, 1))
        blf.disable(f, blf.SHADOW)


CLASSES = (BS_OT_edit, BS_OT_finish)
