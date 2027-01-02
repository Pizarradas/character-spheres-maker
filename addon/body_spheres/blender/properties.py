# SPDX-License-Identifier: MIT
"""Propiedades guardadas en el objeto y en la ventana."""
import bpy
import numpy as np
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

from ..anatomy import labels, proportions
from .figure import KEYS, commit, is_busy, load_tree, rebuild


def _refresh(self, context):
    ob = self.id_data
    if self.enabled:
        rebuild(ob)


def _slider(k):
    key = KEYS[k]

    def update(self, context):
        if is_busy():
            return
        ob = self.id_data
        last = list(self.p_last)
        v = getattr(self, "p_" + key)
        t = load_tree(ob)
        proportions.apply_proportion(t, key, v / last[k])
        last[k] = v
        self.p_last = last
        commit(ob, t)
    return update


def _sel(self):
    return self.nodes[self.active] if 0 <= self.active < len(self.nodes) else None


def _edit(self, fn):
    if _sel(self) is None:
        return
    ob = self.id_data
    t = load_tree(ob)
    fn(t, self.active, self.symmetry)
    commit(ob, t)


def _g_size(self):
    n = _sel(self)
    return n.radius if n else 0.0


def _s_size(self, v):
    _edit(self, lambda t, i, sym: t.scale(i, max(v, 1e-4) / t.R[i], sym))


def _g_shape(self):
    n = _sel(self)
    return tuple(n.shape) if n else (1, 1, 1)


def _s_shape(self, v):
    _edit(self, lambda t, i, sym: t.set_shape(i, v, sym))


def _g_pos(self):
    n = _sel(self)
    return tuple(n.co) if n else (0, 0, 0)


def _s_pos(self, v):
    _edit(self, lambda t, i, sym: t.move(i, np.array(v) - t.C[i], sym))


def _volume_update(self, context):
    if is_busy():
        return
    f = self.vol_amount / self.vol_last
    self.vol_last = self.vol_amount
    t = load_tree(self.id_data)
    t.R[t.V != 0] *= f
    commit(self.id_data, t)


def _g_seam(self):
    n = _sel(self)
    return (0, 0.0) if n is None else ({1: 1, 2: 1, 3: 1, -1: 2, -2: 3}.get(round(n.seam[0]), 0), n.seam[1])


def _s_seam(self, k, v):
    def fn(t, i, sym):
        for j in (i, t.pair(i) if sym else -1):
            if j >= 0:
                t.J[j][k] = (0, 1, -1, -2)[v] if k == 0 else v
    _edit(self, fn)


def _s_fold(self, v):
    def fn(t, i, sym):
        for j in (i, t.pair(i) if sym else -1):
            if j >= 0:
                t.F[j] = v
    _edit(self, fn)


def _g_sign(self):
    n = _sel(self)
    return 0 if n is None else {-1: 1, 2: 2}.get(n.volume, 0)


def _s_sign(self, v):
    def fn(t, i, sym):
        for k in (i, t.pair(i) if sym else -1):
            if k >= 0 and t.V[k]:
                t.V[k] = (1, -1, 2)[v]
    _edit(self, fn)


TAGS = [('NONE', "Sin asignar", "", 0)] + [
    (k, v, "", n + 1) for n, (k, v) in enumerate(labels.LABELS.items())]


def _g_tag(self):
    n = _sel(self)
    return next((x[3] for x in TAGS if n and x[0] == n.tag), 0)


def _s_tag(self, v):
    def fn(t, i, sym):
        for k in (i, t.pair(i)):
            if k >= 0:
                t.T[k] = '' if v == 0 else TAGS[v][0]
    _edit(self, fn)


class BSNode(bpy.types.PropertyGroup):
    co: FloatVectorProperty(size=3)
    radius: FloatProperty(default=0.1)
    parent: IntProperty(default=-1)
    mirror: IntProperty(default=-1)
    shape: FloatVectorProperty(size=3, default=(1, 1, 1))
    rot: FloatVectorProperty(size=4, default=(1, 0, 0, 0))
    tag: StringProperty()
    volume: IntProperty(default=0)
    label: StringProperty()
    seam: FloatVectorProperty(size=2, default=(0, 0))
    fold: FloatProperty(default=1)
    uid: IntProperty(default=0)


def _head_poll(self, ob):
    return ob.type == 'MESH' and not ob.body_spheres.enabled


class BSObject(bpy.types.PropertyGroup):
    enabled: BoolProperty(default=False)
    nodes: CollectionProperty(type=BSNode)
    active: IntProperty(default=-1)
    rev: IntProperty(default=0)
    show_skin: BoolProperty(
        name="Ver piel", default=False, update=_refresh,
        description="Muestra la superficie final en lugar de las esferas (A)")
    symmetry: BoolProperty(
        name="Simetría", default=True,
        description="Lo que hagas en un lado se repite en el otro (X)")
    resolution: IntProperty(
        name="Detalle", default=200, min=30, max=500, soft_max=300, update=_refresh,
        description="Densidad de la malla. Más alto conserva mejor dedos y zonas finas")
    pure: BoolProperty(
        name="Solo esferas", default=False, update=_refresh,
        description="La figura se construye solo con esferas unidas por esferas de enlace, "
                    "sin achatarlas ni añadir volúmenes sueltos")
    density: IntProperty(
        name="Densidad", default=2, min=1, max=6, soft_max=5, update=_refresh,
        description="1 es la malla más simple; cada nivel divide cada cara en cuatro")
    spans: FloatProperty(
        name="Anillos", default=1, min=.25, max=4, step=5, update=_refresh,
        description="Cantidad de anillos de caras entre una esfera y la siguiente")
    web: FloatProperty(
        name="Relleno", default=0, min=0, max=1, step=5, update=_refresh,
        description="Rellena el pliegue donde se separan las ramas: axilas, ingles y dedos")
    blend: FloatProperty(
        name="Fusión", default=0.6, min=0, max=1.5, update=_refresh,
        description="Cuánto se redondean los encuentros, como axilas e ingles")
    smooth: IntProperty(
        name="Alisado", default=4, min=0, max=50, update=_refresh,
        description="Alisa la superficie final")
    curve: FloatProperty(
        name="Curvatura", default=1, min=0, max=1, update=_refresh,
        description="Convierte cuellos, colas o tentáculos en curvas. Las "
                    "articulaciones muy dobladas se mantienen; en 0 todo es recto")
    # esfera elegida, editable con números
    sel_size: FloatProperty(
        name="Tamaño", get=_g_size, set=_s_size, min=0.0001, precision=4, step=0.1,
        unit='LENGTH', description="Radio de la esfera")
    sel_shape: FloatVectorProperty(
        name="Forma", get=_g_shape, set=_s_shape, size=3, min=0.1, max=5, step=2,
        description="Ancho, fondo y largo. El largo sigue la dirección del tramo; "
                    "1 / 1 / 1 es una esfera")
    sel_pos: FloatVectorProperty(
        name="Posición", get=_g_pos, set=_s_pos, size=3, subtype='TRANSLATION',
        unit='LENGTH', description="Posición dentro de la figura")
    sel_tag: EnumProperty(
        name="Parte", items=TAGS, get=_g_tag, set=_s_tag,
        description="A qué parte del cuerpo pertenece. Lo usan Proporciones y Piezas")
    sel_sign: EnumProperty(
        name="Efecto", get=_g_sign, set=_s_sign, items=[
            ('ADD', "Abultar", "El volumen suma", 'ADD', 0),
            ('CARVE', "Hundir", "El volumen excava", 'REMOVE', 1),
            ('PART', "Pieza", "No se funde: ojos, nariz, dientes, placas",
             'MESH_UVSPHERE', 2)])
    vol_amount: FloatProperty(
        name="Intensidad", default=1, min=0.2, max=3, soft_min=0.5, soft_max=1.6, step=1,
        update=_volume_update, description="Agranda o reduce todos los volúmenes a la vez")
    vol_last: FloatProperty(default=1)
    # proporciones
    p_last: FloatVectorProperty(size=len(KEYS), default=[1.0] * len(KEYS))
    join: EnumProperty(
        name="Acabado", default='FUSED', update=_refresh, items=[
            ('FUSED', "Fundido", "Una sola piel continua"),
            ('PIECES', "Por piezas", "Masas separadas que se solapan, como un maniquí. "
                                     "Ideal para personajes estilizados"),
            ('CUT', "Maniquí", "Silueta continua cortada por juntas finas"),
            ('ADAPTIVE', "Ligera", "Malla ligera de quads que sigue las esferas. "
                                   "Dedos y piernas nunca se funden entre sí")])
    gap: FloatProperty(
        name="Junta", default=.75, min=.2, max=4, update=_refresh,
        description="Ancho y bisel de las juntas del maniquí")
    sel_cut: EnumProperty(
        name="Junta", get=lambda s: _g_seam(s)[0], set=lambda s, v: _s_seam(s, 0, v), items=[
            ('AUTO', "Auto", "Corta en los estrechamientos y al cambiar de parte", 0),
            ('YES', "Sí", "Corta siempre en esta esfera", 1),
            ('NO', "No", "No corta aquí", 2),
            ('JOINED', "Unida", "Rama que forma una sola pieza con su padre, "
                                "como los dedos con la palma", 3)])
    sel_arch: FloatProperty(
        name="Arco", get=lambda s: _g_seam(s)[1], set=lambda s, v: _s_seam(s, 1, v),
        min=-2, max=2, step=2, description="Curva la junta hacia arriba o hacia abajo")
    sel_fold: FloatProperty(
        name="Pliegue", get=lambda s: getattr(_sel(s), "fold", 1.0), set=_s_fold, min=0, max=2, step=5,
        description="Cómo se unen las ramas que nacen de esta esfera: 0 marca el pliegue, "
                    "1 sigue el ajuste de la figura y 2 lo rellena del todo")
    show_groups: BoolProperty(
        name="Colorear grupos", default=False, update=_refresh,
        description="Cada parte de un color. Son los mismos grupos (face sets) "
                    "que tendrás al esculpir")
    guide: BoolProperty(
        name="Guía de cabezas", default=False,
        description="Líneas a cada altura de cabeza y en la mitad del cuerpo, "
                    "para comprobar proporciones")
    # cabeza propia
    head_object: PointerProperty(
        name="Cabeza", type=bpy.types.Object, poll=_head_poll,
        description="Malla de tu cabeza. No se modifica: solo se coloca y escala el objeto")
    head_on: BoolProperty(default=False, update=_refresh)
    head_matrix: FloatVectorProperty(size=16)
    # en las mallas creadas: sus esferas y cómo eran al crearla
    source: PointerProperty(type=bpy.types.Object)
    origin: StringProperty()


TOOLS = [
    ('ADD', "Añadir", "Saca esferas nuevas o inserta en un tramo (Q)", 'ADD', 0),
    ('MOVE', "Mover", "Mueve una esfera, o la rama si arrastras un tramo (G)",
     'EMPTY_ARROWS', 1),
    ('SCALE', "Tamaño", "Agranda o reduce (S)", 'FULLSCREEN_ENTER', 2),
    ('SHAPE', "Forma", "Achata o estira la esfera según lo que ves (F)", 'MESH_CAPSULE', 3),
    ('ROTATE', "Rotar", "Gira la rama desde su articulación, para posar (R)",
     'DRIVER_ROTATIONAL_DIFFERENCE', 4),
    ('VOLUME', "Volumen", "Abulta o hunde la superficie donde arrastres (V)", 'SPHERECURVE', 5),
]


class BSWindow(bpy.types.PropertyGroup):
    silhouette: BoolProperty(default=False)
    shading: StringProperty()
    editing: StringProperty()
    review: StringProperty()        # [figura, revisión, [[esfera, aviso]]] en JSON
    tool: EnumProperty(name="Herramienta", items=TOOLS)
    help: BoolProperty(name="Ayuda en pantalla", default=True,
                       description="Muestra los controles sobre la vista (H)")


for _k, (_key, _name, _desc) in enumerate(proportions.PROPS):
    BSObject.__annotations__["p_" + _key] = FloatProperty(
        name=_name, default=1, min=0.2, max=4, soft_min=0.5, soft_max=2, step=1,
        description=_desc + ". Respeta los cambios hechos a mano", update=_slider(_k))


CLASSES = (BSNode, BSObject, BSWindow)
