"""Actualizar una malla sin perder lo pintado ni lo esculpido."""
import numpy as np
import pytest

pytestmark = pytest.mark.blender


@pytest.fixture
def ops():
    import body_spheres
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body_spheres.register()
    yield bpy.ops.body_spheres
    body_spheres.unregister()


def active():
    import bpy
    return bpy.context.view_layer.objects.active


def coords(ob):
    V = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", V)
    return V.reshape(-1, 3)


def forearm(src):
    """Centro y radio de la segunda esfera de un brazo del lado +X."""
    ns = src.body_spheres.nodes
    k = [n for n in ns if n.tag == 'arm' and n.co[0] > 0 and not n.volume][2]
    return np.array(k.co), k.radius


def work(ob, spot, r):
    """Esculpe un bulto, lo pinta de rojo y le da peso y material."""
    import bpy
    V = coords(ob)
    w = np.clip(1.6 - np.linalg.norm(V - spot, axis=1) / r, 0, 1)
    assert w.max() > .3
    N = np.array([v.normal[:] for v in ob.data.vertices])
    ob.data.vertices.foreach_set("co", (V + N * (w * r * .5)[:, None]).ravel())
    c = ob.data.color_attributes.new("Color", 'FLOAT_COLOR', 'POINT')
    c.data.foreach_set("color", np.stack([w, 0 * w, 1 - w, 0 * w + 1], 1).ravel())
    k = ob.data.color_attributes.new("Esquina", 'BYTE_COLOR', 'CORNER')
    for i, v in enumerate(ob.data.loops):
        k.data[i].color = (w[v.vertex_index] > 0, 0, 0, 1)
    g = ob.vertex_groups.new(name="bulto")
    g.add(np.flatnonzero(w > 0).tolist(), 1, 'REPLACE')
    for name in ("uno", "dos"):
        ob.data.materials.append(bpy.data.materials.new(name))
    for p in ob.data.polygons:
        p.material_index = int(w[list(p.vertices)].min() > 0)
    ob.modifiers.new("Alisar", 'SMOOTH')


def bump(ob):
    """Altura del relieve respecto a la forma de partida, y color rojo, por vértice."""
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.attributes["bs_base"].data.foreach_get("vector", a)
    c = np.empty(len(ob.data.vertices) * 4)
    ob.data.attributes["Color"].data.foreach_get("color", c)
    return np.linalg.norm(coords(ob) - a.reshape(-1, 3), axis=1), c.reshape(-1, 4)[:, 0]


def check(ob, src, high, slack=.25):
    spot, r = forearm(src)
    h, red = bump(ob)
    near = np.linalg.norm(coords(ob) - spot, axis=1) < 3 * r
    assert abs(h.max() / high - 1) < slack, "el relieve conserva su altura"
    assert near[h.argmax()] and near[red.argmax()], "y sigue en el mismo brazo"
    assert h[~near].max() < .1 * high and red[~near].max() < .1
    assert ob.vertex_groups[0].name == "bulto"
    held = {v.index for v in ob.data.vertices if any(g.weight > .5 for g in v.groups)}
    assert held and near[list(held)].mean() > .95
    assert [m.name.split('.')[0] for m in ob.data.materials] == ["uno", "dos"]
    painted = [p for p in ob.data.polygons if p.material_index == 1]
    assert painted and all(near[list(p.vertices)].any() for p in painted)
    assert ob.modifiers[0].type == 'SMOOTH'
    assert ob.data.color_attributes.get("Esquina").domain == 'CORNER'


def start(ops, join="ADAPTIVE", **options):
    ops.figure(kind="WOMAN")
    src = active()
    s = src.body_spheres
    s.join, s.density, s.resolution = join, 3, 110
    for k, v in options.items():
        setattr(s, k, v)
    ops.convert()
    ob = active()
    spot, r = forearm(src)
    work(ob, spot, r)
    return src, ob, bump(ob)[0].max()


def pick(ob):
    import bpy
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.hide_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


@pytest.mark.parametrize("join", ["ADAPTIVE", "FUSED", "PIECES"])
def test_pose_keeps_the_work(ops, join):
    src, ob, high = start(ops, join)
    ops.to_spheres()
    assert active() == src and ob.hide_get()
    ops.pose(kind="RUN")
    assert ops.update_mesh() == {"FINISHED"}
    assert active() == ob and src.hide_get() and not ob.hide_get()
    check(ob, src, high)


@pytest.mark.parametrize("join", ["ADAPTIVE", "FUSED"])
def test_density_and_finish_can_change(ops, join):
    src, ob, high = start(ops, join)
    pick(src)
    src.body_spheres.join = "FUSED" if join == "ADAPTIVE" else "ADAPTIVE"
    src.body_spheres.density = 4
    ops.update_mesh()
    check(ob, src, high)


def test_new_and_deleted_spheres(ops):
    src, ob, high = start(ops)
    pick(src)
    ops.part_add(name="horns")
    ops.part_add(name="mitten")
    assert ops.update_mesh() == {"FINISHED"}
    check(ob, src, high)


def test_same_faces_leave_everything_else_alone(ops):
    """Si solo se han movido esferas se conservan hasta las UV y las costuras."""
    src, ob, high = start(ops)
    uv = ob.data.uv_layers.new(name="UV")
    uv.data[5].uv = (.25, .75)
    ob.data.edges[7].use_seam = True
    me = ob.data
    pick(src)
    src.body_spheres.active = next(i for i, n in enumerate(src.body_spheres.nodes) if n.tag == 'arm')
    src.body_spheres.sel_size *= 1.05
    ops.update_mesh()
    assert ob.data == me and me.edges[7].use_seam and me.uv_layers[0].data[5].uv[:] == (.25, .75)
    check(ob, src, high)


def test_updating_twice_does_not_add_up(ops):
    src, ob, high = start(ops)
    before = coords(ob)
    for _ in range(3):
        ops.update_mesh()
    assert np.allclose(coords(ob), before, atol=1e-5)
    ops.to_spheres()
    for kind in ("RUN", "A"):
        pick(src)
        ops.pose(kind=kind)
        ops.update_mesh()
    check(ob, src, high)


def test_previous_mesh_is_kept_once(ops):
    import bpy
    src, ob, _ = start(ops)
    for kind in ("GUARD", "RUN"):
        before = coords(ob)
        pick(src)
        ops.pose(kind=kind)
        ops.update_mesh()
    kept = [o for o in bpy.data.objects if o.name.startswith(ob.name + "_anterior")]
    assert len(kept) == 1 and kept[0].hide_get()
    assert np.array_equal(coords(kept[0]), before)


def test_what_cannot_be_updated_is_left_alone(ops):
    src, ob, _ = start(ops)
    before = coords(ob)
    ob.shape_key_add(name="Base")
    assert ops.update_mesh() == {"CANCELLED"}
    ob.shape_key_clear()
    ob.data.attributes.remove(ob.data.attributes["bs_base"])
    assert ops.update_mesh() == {"CANCELLED"}
    assert np.array_equal(coords(ob), before)


def test_figure_without_mesh(ops):
    ops.figure(kind="MAN")
    assert ops.update_mesh() == {"CANCELLED"}


def test_link_survives_saving(ops, tmp_path):
    import bpy
    src, ob, high = start(ops)
    names = src.name, ob.name
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "x.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "x.blend"))
    src, ob = (bpy.data.objects[n] for n in names)
    pick(src)
    ops.pose(kind="RUN")
    ops.update_mesh()
    check(ob, src, high)


def test_fold_of_the_chosen_sphere(ops):
    ops.figure(kind="WOMAN")
    s = active().body_spheres
    s.active = next(i for i, n in enumerate(s.nodes) if n.mirror not in (-1, i))
    twin = s.nodes[s.active].mirror
    s.sel_fold = .2
    assert abs(s.nodes[twin].fold - .2) < 1e-6
