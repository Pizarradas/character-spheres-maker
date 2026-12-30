import numpy as np
import pytest
from body_spheres.core import Tree, bad_edges, clean_skin, skin_mesh, spheres_mesh
from body_spheres.core.rotation import qarc, qmat


@pytest.fixture
def limb():
    t = Tree([(0, 0, 0)], [.2], [-1], [0])
    a = t.add(0, (.5, 0, 0), .15, True)
    t.add(a, (1, 0, .2), .1, True)
    return t


def test_symmetric_add_creates_pair(limb):
    assert len(limb) == 5
    assert limb.is_symmetric()


def test_rotate_keeps_lengths_and_is_reversible(limb, lengths):
    before = limb.copy()
    limb.rotate(1, (0, 1, 0), .8, True)
    assert np.allclose(lengths(limb), lengths(before))
    assert limb.is_symmetric()
    limb.rotate(1, (0, 1, 0), -.8, True)
    assert np.allclose(limb.C, before.C)


def test_symmetrize_adds_and_removes(limb):
    limb.add(1, (.5, 0, .5), .05, False)
    assert not limb.is_symmetric()
    more, less = limb.copy(), limb.copy()
    more.symmetrize(True)
    less.symmetrize(False)
    assert (len(more), len(less)) == (7, 5)
    assert more.is_symmetric() and less.is_symmetric()


def test_skin_is_closed(limb):
    _, faces, bad = clean_skin(limb, 60, .6, 3)
    assert bad == 0 and len(faces) > 100


def test_quick_skin_and_spheres_view(limb):
    vertices, faces = skin_mesh(limb, 40, quick=True)
    assert faces.max() < len(vertices)
    vertices, faces, materials = spheres_mesh(limb)
    assert len(faces) == len(materials) and faces.max() < len(vertices)


def test_bad_edges_detects_a_hole(limb):
    _, faces, _ = clean_skin(limb, 60, .6, 3)
    assert bad_edges(faces[1:]) > 0


def test_support_spheres_sit_on_both_sides(limb):
    line = limb.C[0].copy(), limb.C[1].copy(), limb.C[3].copy()
    assert limb.support(1, True) == 2
    assert len(limb) == 9 and limb.is_symmetric()
    near = [int(limb.P[1]), limb.links_from(1)[0]]
    for k, (a, b) in zip(near, (line[:2], line[1:])):
        assert np.linalg.norm(np.cross(limb.C[k] - a, b - a)) < 1e-9
    assert limb.support(1, True) == 0       # ya están puestas


def test_support_needs_a_joint(limb):
    assert limb.support(0, True) == 0       # la raíz
    assert limb.support(3, True) == 0       # una punta


def test_twist_leaves_the_chosen_sphere_still(limb, lengths):
    tip = limb.add(3, (1, .4, .2), .1, True)
    before = limb.copy()
    assert limb.twist(1, .9, True, 3)
    assert np.allclose(limb.C[[0, 3]], before.C[[0, 3]])
    assert np.linalg.norm(limb.C[tip] - before.C[tip]) > .1
    assert np.allclose(lengths(limb), lengths(before)) and limb.is_symmetric()
    assert not limb.twist(0, .9, True)


@pytest.mark.parametrize("a", [(0, 0, 1), (1, 0, 0), (.6, -.8, 0)])
def test_arc_between_opposite_directions(a):
    a = np.array(a, float)
    assert np.allclose(qmat(qarc(a, -a)) @ a, -a)
