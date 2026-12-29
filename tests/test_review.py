"""Revisión de la estructura: detecta los fallos y no molesta con figuras sanas."""
import numpy as np
import pytest
from body_spheres.anatomy import poses
from body_spheres.catalog import zspheres
from body_spheres.core import Tree
from body_spheres.core.review import ADVICE, review


def keys(t):
    return {key for _, key in review(t)}


def chain(*points, r=.1):
    t = Tree([points[0]], [r], [-1], [0])
    for p in points[1:]:
        t.add(len(t) - 1, p, r, False)
    return t


def star(n):
    t = Tree([(0, 0, 0)], [1.], [-1], [0])
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        t.add(0, (3 * np.cos(a), 0, 3 * np.sin(a)), .1, False)
    return t


def hidden():
    t = Tree([(0, 0, 0)], [1.], [-1], [0])
    t.add(0, (.2, 0, 0), .3, False)
    return t


def twins():
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    for x in (0, .05):
        t.add(0, (x, 0, -1), .2, False)
    return t


def forks():
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    k = t.add(0, (0, 0, .2), .3, False)
    for i, x in ((0, 1), (0, -1), (k, 1), (k, -1)):
        t.add(i, (x, 0, t.C[i][2] * 3), .1, False)
    return t


BROKEN = {
    'HIDDEN': hidden, 'TWINS': twins, 'FORKS': forks, 'CROWD': lambda: star(14),
    'SHARP': lambda: chain((0, 0, 0), (0, 0, 1), (.9, 0, .8)),
    'CROSS': lambda: chain((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0), (.05, 0, 0)),
}


@pytest.mark.parametrize("key", ADVICE)
def test_detects(key):
    assert key in keys(BROKEN[key]())


def test_straight_chain_is_fine():
    assert not review(chain((0, 0, 0), (0, 0, 1), (0, 0, 2)))


@pytest.mark.parametrize("kind", zspheres.FIGURES)
def test_included_figures_are_clean(kind):
    assert not review(zspheres.figure(kind))


@pytest.mark.parametrize("name", poses.POSES)
def test_poses_are_clean(name):
    t = zspheres.figure("MAN")
    poses.pose(t, name)
    assert not review(t)


def test_support_solves_a_sharp_bend():
    t = BROKEN['SHARP']()
    assert t.support(1, False) == 2
    assert 'SHARP' not in keys(t)
