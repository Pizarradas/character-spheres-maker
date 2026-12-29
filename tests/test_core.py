import numpy as np
import pytest
from body_spheres.core import Tree, bad_edges, clean_skin, skin_mesh, spheres_mesh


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
