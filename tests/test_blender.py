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
    ops.structure(kind="WOMAN")
    ob = active()
    assert ob.data.materials[13].name.startswith("BS Articulación")
    spheres = len(ob.data.vertices)
    ops.pose(kind="RUN")
    ob.body_spheres.show_skin = True
    assert len(ob.data.vertices) not in (0, spheres)


def test_sliders_and_pieces(ops):
    ops.structure(kind="MAN")
    s = active().body_spheres
    s.p_legs = 1.3
    ops.part_add(name="hand_wide")
    ops.symmetrize(side="POS")
    ops.volume_set(kind="MUSCLES")
    assert any(n.volume for n in s.nodes)


@pytest.mark.parametrize("create", [
    lambda ops: ops.structure(kind="MAN"), lambda ops: ops.animal(kind="FOX")])
def test_convert_has_one_root_bone(ops, create):
    create(ops)
    ops.convert(armature=True)
    rig = active()
    assert rig.type == "ARMATURE"
    assert [b.name.split("_")[0] for b in rig.data.bones if not b.parent] == ["Raíz"]


def test_library_round_trip(ops):
    ops.structure(kind="MAN")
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
    ops.zsphere(kind="WOMAN")
    ob = active()
    s = ob.body_spheres
    assert s.pure and s.join == "ADAPTIVE"
    ops.pose(kind="GUARD")
    s.show_skin = True
    base = len(ob.data.polygons)
    s.density = 3
    assert len(ob.data.polygons) == base * 4
    ops.part_add(name="hand5")
    ops.part_add(name="horns")
    assert not any(n.volume for n in s.nodes)
    assert all(abs(k - 1) < 1e-6 for n in s.nodes for k in n.shape)
    ops.convert(armature=True)
    assert active().type == "ARMATURE"


def test_older_figure_to_only_spheres(ops):
    ops.structure(kind="MAN")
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
