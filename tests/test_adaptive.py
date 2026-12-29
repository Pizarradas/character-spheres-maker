"""Figuras de solo esferas y su malla adaptativa."""
import numpy as np
import pytest
from body_spheres.anatomy import poses, volumes
from body_spheres.catalog import animals, zspheres
from body_spheres.core import Tree, adaptive_mesh, bad_edges, chain_mesh


def volume(V, F):
    P = V[F]
    a, b, c, d = (P[:, k] for k in range(4))
    return float((a * (np.cross(b, c) + np.cross(c, d))).sum() / 6)


@pytest.mark.parametrize("kind", zspheres.FIGURES)
def test_only_spheres(kind):
    t = zspheres.figure(kind)
    assert (t.S == 1).all() and (t.V <= 0).all()       # las cuencas también son esferas
    assert (t.V == -1).any()
    assert t.is_symmetric() == (kind != "SNAKE")


@pytest.mark.parametrize("density", [1, 2, 3])
@pytest.mark.parametrize("kind", zspheres.FIGURES)
def test_mesh_is_closed_quads(kind, density):
    V, F, own = adaptive_mesh(zspheres.figure(kind), density)
    assert F.shape[1] == 4 and all(len(set(f)) == 4 for f in F.tolist())
    assert bad_edges(F) == 0 and np.isfinite(V).all()
    assert volume(V, F) > 0 and len(own) == len(V)


@pytest.mark.parametrize("kind", animals.ANIMALS)
def test_older_figures_also_work(kind):
    _, F, _ = adaptive_mesh(animals.ANIMALS[kind][2](), 2)
    assert bad_edges(F) == 0


@pytest.mark.parametrize("name", poses.POSES)
def test_poses_stay_closed(name):
    t = zspheres.figure("WOMAN")
    assert poses.pose(t, name)
    assert bad_edges(adaptive_mesh(t, 2)[1]) == 0


@pytest.mark.parametrize("kind", ["WOMAN", "MAN", "BEAST"])
def test_skin_keeps_the_form(kind):
    """La piel llega a la punta de cada extremo y no se despega de las esferas."""
    t = zspheres.figure(kind).only_spheres()        # sin cuencas: una boca vacía la punta
    V, _, _ = adaptive_mesh(t, 4)
    for i in range(len(t)):
        if not t.links_from(i):
            u = t.direction(i) / np.linalg.norm(t.direction(i))
            assert np.linalg.norm(V - t.C[i] - u * t.R[i], axis=1).min() < .3 * t.R[i], (i, t.T[i])
    gap = np.full(len(V), np.inf)
    for p, i in t.segments():
        for u in np.linspace(0, 1, 25):
            c, r = t.C[p] * (1 - u) + t.C[i] * u, t.R[p] * (1 - u) + t.R[i] * u
            gap = np.minimum(gap, abs(np.linalg.norm(V - c, axis=1) - r) / r)
    assert np.percentile(gap, 95) < .05


def test_close_limbs_do_not_merge():
    """Dos ramas pegadas siguen separadas: la malla tiene la forma de una esfera."""
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    for x in (.1, .21):
        k = t.add(0, (x, 0, -.5), .1, True)
        t.add(k, (x, 0, -1.2), .1, True)
    V, F, _ = adaptive_mesh(t, 3)
    assert bad_edges(F) == 0 and len(V) - len(F) == 2


def test_symmetric_figure_gives_symmetric_mesh():
    V, _, _ = adaptive_mesh(zspheres.figure("MAN"), 2)
    mirror = V * (-1, 1, 1)
    far = max(np.linalg.norm(V - p, axis=1).min() for p in mirror)
    assert far < 1e-6


def test_single_sphere():
    V, F, _ = adaptive_mesh(Tree([(0, 0, 0)], [2.], [-1], [0]), 3)
    assert bad_edges(F) == 0 and abs(np.linalg.norm(V, axis=1) - 2).max() < .1


def test_view_is_made_of_spheres():
    t = zspheres.figure("WOMAN")
    V, F, kind = chain_mesh(t)
    assert len(F) == len(kind) and len(V) // len(F) == 1
    assert set(np.unique(kind)) == {4, 14, 15, 16}     # 4: las cuencas de la cara


@pytest.mark.parametrize("web", [.4, 1])
@pytest.mark.parametrize("kind", zspheres.FIGURES)
def test_web_fills_the_folds(kind, web):
    t = zspheres.figure(kind)
    V, F, _ = adaptive_mesh(t, 2, web=web)
    plain, G, _ = adaptive_mesh(t, 2)
    assert bad_edges(F) == 0 and np.array_equal(F, G)
    assert volume(plain, G) < volume(V, F) < 1.15 * volume(plain, G)


def test_web_keeps_limbs_apart():
    """La membrana llega solo a la ramificación: lejos de ella nada cambia."""
    t = zspheres.figure("WOMAN")
    plain, web = (adaptive_mesh(t, 3, web=w)[0] for w in (0, 1))
    moved = np.linalg.norm(web - plain, axis=1)
    shin = (plain[:, 2] > .12) & (plain[:, 2] < .25)
    assert moved.max() > .005 and moved[shin].max() < 1e-5


@pytest.mark.parametrize("density", [1, 2, 3])
def test_socket_sinks_the_mesh(density):
    t = Tree([(0, 0, 0)], [1.], [-1], [0])
    t.add_volume(0, (.4, -.75, .2), .25, True, -1)
    V, F, _ = adaptive_mesh(t, density)
    assert bad_edges(F) == 0 and len(V) - len(F) == 2 and volume(V, F) > 0
    assert np.linalg.norm(V, axis=1).min() < .8
    assert max(np.linalg.norm(V - p, axis=1).min() for p in V * (-1, 1, 1)) < 1e-6


@pytest.mark.parametrize("kind", zspheres.FIGURES)
def test_face_sockets_stay_closed(kind):
    t = zspheres.figure(kind)
    own = int((t.V == -1).sum())
    made = volumes.add_sockets(t)
    assert made == (0 if kind in ("SPIDER", "SNAKE") else 3)       # sin cabeza central conservan las suyas
    assert volumes.add_sockets(t) == made and int((t.V == -1).sum()) == (made or own)
    V, F, _ = adaptive_mesh(t, 3)
    assert bad_edges(F) == 0 and np.isfinite(V).all()
    assert not t.is_symmetric() or max(np.linalg.norm(V - p, axis=1).min() for p in V * (-1, 1, 1)) < 1e-6
