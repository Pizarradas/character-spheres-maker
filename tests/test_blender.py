"""Flujo completo dentro de Blender, sin interfaz."""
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


def test_structure_pose_and_views(ops):
    ops.figure(kind="WOMAN")
    ob = active()
    ob.body_spheres.pure = False       # figura antigua, con formas y volúmenes
    assert ob.data.materials[13].name.startswith("BS Articulación")
    spheres = len(ob.data.vertices)
    ops.pose(kind="RUN")
    ob.body_spheres.show_skin = True
    assert len(ob.data.vertices) not in (0, spheres)


def test_sign_of_a_volume_respects_the_symmetry(ops):
    ops.figure(kind="WOMAN")
    s = active().body_spheres
    s.active = next(i for i, n in enumerate(s.nodes) if n.volume and n.mirror not in (-1, i))
    twin = s.nodes[s.active].mirror
    s.symmetry = False
    s.sel_sign = 'PART'
    assert s.nodes[s.active].volume == 2 and s.nodes[twin].volume == -1


def test_sliders_and_pieces(ops):
    ops.figure(kind="MAN")
    s = active().body_spheres
    s.p_legs = 1.3
    ops.part_add(name="hand_wide")
    ops.symmetrize(side="POS")
    ops.volume_set(kind="MUSCLES")
    assert any(n.volume for n in s.nodes)


@pytest.mark.parametrize("create", [
    lambda ops: ops.figure(kind="MAN"), lambda ops: ops.hero(kind="TITAN")])
def test_convert_has_one_root_bone(ops, create):
    create(ops)
    ops.convert(armature=True)
    rig = active()
    assert rig.type == "ARMATURE"
    assert [b.name.split("_")[0] for b in rig.data.bones if not b.parent] == ["Raíz"]


def test_library_round_trip(ops):
    ops.figure(kind="MAN")
    nodes = len(active().body_spheres.nodes)
    ops.save(what="FIGURE", name="prueba de tests")
    ops.figure_add(name="prueba de tests.json")
    assert len(active().body_spheres.nodes) == nodes
    ops.library_delete(name="prueba de tests.json")


def test_register_twice(ops):
    import body_spheres
    body_spheres.unregister()
    body_spheres.register()


def test_only_spheres_flow(ops):
    ops.figure(kind="WOMAN")
    ob = active()
    s = ob.body_spheres
    assert s.pure and s.join == "ADAPTIVE"
    ops.pose(kind="GUARD")
    s.show_skin, s.density = True, 2
    base = len(ob.data.polygons)
    s.density = 3
    assert len(ob.data.polygons) == base * 4
    ops.part_add(name="hand5")
    ops.part_add(name="horns")
    assert not any(n.volume > 0 for n in s.nodes)
    assert all(abs(k - 1) < 1e-6 for n in s.nodes for k in n.shape)
    ops.convert(armature=True)
    assert active().type == "ARMATURE"


def test_older_figure_to_only_spheres(ops):
    ops.figure(kind="MAN")
    active().body_spheres.pure = False
    ops.volume_set(kind="MUSCLES")
    assert any(n.volume > 0 for n in active().body_spheres.nodes)
    ops.only_spheres()
    s = active().body_spheres
    s.show_skin = True
    assert s.pure and not any(n.volume for n in s.nodes)
    assert all(len(p.vertices) == 4 for p in active().data.polygons)


def test_new_figure_starts_with_one_sphere(ops):
    ops.new()
    assert active().body_spheres.pure
    active().body_spheres.show_skin = True
    assert len(active().data.polygons) == 24


def test_sockets_support_and_review(ops):
    import json

    import bpy
    ops.figure(kind="WOMAN")
    s = active().body_spheres
    ops.volume_set(kind="FACE")
    assert sum(n.volume == -1 for n in s.nodes) == 3
    ops.part_add(name="horns")
    assert sum(n.volume == -1 for n in s.nodes) == 3
    s.active = -1
    assert ops.support() == {"CANCELLED"}       # la figura ya trae sus apoyos
    ops.review()
    name, rev, found = json.loads(bpy.context.window_manager.body_spheres.review)
    assert (name, rev, found) == (active().name, s.rev, [])


def test_convert_with_levels(ops):
    import bpy
    ops.figure(kind="MAN")
    s = active().body_spheres
    s.show_skin, s.density = True, 3
    skin = len(active().data.polygons)
    ops.convert(levels=True)
    ob = active()
    assert ob.modifiers[0].type == "MULTIRES" and ob.modifiers[0].total_levels == 2
    assert len(ob.data.polygons) * 16 == skin
    high = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert len(high.data.polygons) == skin


def test_web_is_saved_with_the_figure(ops):
    ops.figure(kind="WOMAN")
    active().body_spheres.web = .7
    ops.save(what="FIGURE", name="prueba de membrana")
    ops.figure_add(name="prueba de membrana.json")
    assert abs(active().body_spheres.web - .7) < 1e-6
    ops.library_delete(name="prueba de membrana.json")


def test_support_adds_spheres(ops):
    ops.figure(kind="FOX")
    s = active().body_spheres
    n, s.active = len(s.nodes), -1
    ops.support()
    assert len(s.nodes) > n
