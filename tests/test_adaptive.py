"""Figuras de solo esferas y su malla adaptativa."""
from itertools import permutations

import numpy as np
import pytest
from body_spheres.anatomy import poses, volumes
from body_spheres.catalog import characters, figures, mannequins
from body_spheres.core import Tree, adaptive_mesh, bad_edges, chain_mesh
from body_spheres.core.adaptive import _assign, _Envelope, _in_line


def volume(V, F):
    P = V[F]
    a, b, c, d = (P[:, k] for k in range(4))
    return float((a * (np.cross(b, c) + np.cross(c, d))).sum() / 6)


@pytest.mark.parametrize("kind", figures.FIGURES)
def test_only_spheres(kind):
    t = figures.figure(kind)
    assert (t.S == 1).all() and (t.V <= 0).all()       # las cuencas también son esferas
    assert (t.V == -1).any()
    assert t.is_symmetric() == (kind != "SNAKE")


@pytest.mark.parametrize("density", [1, 2, 3])
@pytest.mark.parametrize("kind", figures.FIGURES)
def test_mesh_is_closed_quads(kind, density):
    V, F, own = adaptive_mesh(figures.figure(kind), density)
    assert F.shape[1] == 4 and all(len(set(f)) == 4 for f in F.tolist())
    assert bad_edges(F) == 0 and np.isfinite(V).all()
    assert volume(V, F) > 0 and len(own) == len(V)


@pytest.mark.parametrize("kind", characters.SPECIES)
def test_older_figures_also_work(kind):
    _, F, _ = adaptive_mesh(characters.character(kind), 2)
    assert bad_edges(F) == 0


@pytest.mark.parametrize("name", poses.POSES)
def test_poses_stay_closed(name):
    t = figures.figure("WOMAN")
    assert poses.pose(t, name)
    assert bad_edges(adaptive_mesh(t, 2)[1]) == 0


@pytest.mark.parametrize("kind", ["WOMAN", "MAN", "BEAST"])
def test_skin_keeps_the_form(kind):
    """La piel llega a la punta de cada extremo y no se despega de las esferas."""
    t = figures.figure(kind).only_spheres()        # sin cuencas: una boca vacía la punta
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
    V, _, _ = adaptive_mesh(figures.figure("MAN"), 2)
    mirror = V * (-1, 1, 1)
    far = max(np.linalg.norm(V - p, axis=1).min() for p in mirror)
    assert far < 1e-6


def test_single_sphere():
    V, F, _ = adaptive_mesh(Tree([(0, 0, 0)], [2.], [-1], [0]), 3)
    assert bad_edges(F) == 0 and abs(np.linalg.norm(V, axis=1) - 2).max() < .1


def test_view_is_made_of_spheres():
    t = figures.figure("WOMAN")
    V, F, kind = chain_mesh(t)
    assert len(F) == len(kind) and len(V) // len(F) == 1
    assert set(np.unique(kind)) == {4, 14, 15, 16}     # 4: las cuencas de la cara


@pytest.mark.parametrize("web", [.4, 1])
@pytest.mark.parametrize("kind", figures.FIGURES)
def test_web_fills_the_folds(kind, web):
    t = figures.figure(kind)
    V, F, _ = adaptive_mesh(t, 2, web=web)
    plain, G, _ = adaptive_mesh(t, 2)
    assert bad_edges(F) == 0 and np.array_equal(F, G)
    assert volume(plain, G) < volume(V, F) < 1.15 * volume(plain, G)


def test_web_keeps_limbs_apart():
    """La membrana llega solo a la ramificación: lejos de ella nada cambia."""
    t = figures.figure("WOMAN")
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


@pytest.mark.parametrize("kind", figures.FIGURES)
def test_face_sockets_stay_closed(kind):
    t = figures.figure(kind)
    own = int((t.V == -1).sum())
    made = volumes.add_sockets(t)
    assert made == (0 if kind in ("SPIDER", "SNAKE") else 3)       # sin cabeza central conservan las suyas
    assert volumes.add_sockets(t) == made and int((t.V == -1).sum()) == (made or own)
    V, F, _ = adaptive_mesh(t, 3)
    assert bad_edges(F) == 0 and np.isfinite(V).all()
    assert not t.is_symmetric() or max(np.linalg.norm(V - p, axis=1).min() for p in V * (-1, 1, 1)) < 1e-6


# -- calidad de la malla ---------------------------------------------------
ALL = {**{k: lambda k=k: figures.figure(k) for k in figures.FIGURES},
       **{k: lambda k=k: mannequins.mannequin(k) for k in mannequins.FIGURES},
       **{k: lambda k=k: characters.character(k) for k in characters.SPECIES}}


def folded(V, F):
    """Caras con alguna esquina vuelta del revés."""
    P = V[F]
    n = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])
    corners = [(np.cross(P[:, (k + 1) % 4] - P[:, k], P[:, k - 1] - P[:, k]) * n).sum(1) for k in range(4)]
    return int((np.min(corners, 0) <= 0).sum())


def real_volume(t):
    """Volumen de las esferas y sus tramos. De cada tramo se muestrea lo que no está
    ya en los anteriores: así el error no depende de lo vacía que esté la caja."""
    rng, u = np.random.default_rng(0), np.linspace(0, 1, 16)[:, None]
    balls = [(t.C[p] * (1 - u) + t.C[i] * u, t.R[p] * (1 - u) + t.R[i] * u) for p, i in t.segments()]

    def inside(P, k):
        c, r = balls[k]
        return (((P[:, None] - c) ** 2).sum(2) < (r ** 2).T).any(1)
    total = 0.0
    for k, (c, r) in enumerate(balls):
        lo, hi = (c - r).min(0), (c + r).max(0)
        P = rng.uniform(lo, hi, (3000, 3))
        P = P[inside(P, k)]
        for j in range(k):
            P = P[~inside(P, j)]
        total += len(P) / 3000 * float(np.prod(hi - lo))
    return total


def random_tree(seed):
    r = np.random.default_rng(seed)
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    for _ in range(r.integers(3, 22)):
        p = int(r.integers(len(t)))
        if t.V[p]:
            continue
        d = r.normal(size=3)
        d /= np.linalg.norm(d)
        size = t.R[p] * r.uniform(.5, 1.1)
        co = t.C[p] + d * r.uniform(.6, 3) * (t.R[p] + size) * .6
        if r.random() < .35 and t.is_central(p):
            co[0] = 0
        t.add(p, co, size, True)
        if r.random() < .15:
            t.add_volume(p, t.C[p] + d * t.R[p] * .9, .3 * t.R[p], True, -1)
    return t


def shuffled(t, seed=1):
    """La misma figura con las esferas guardadas en otro orden."""
    p = np.r_[0, 1 + np.random.default_rng(seed).permutation(len(t) - 1)]
    new = np.argsort(p)
    ids = lambda x: [int(new[k]) if k >= 0 else -1 for k in x[p]]
    return Tree(t.C[p], t.R[p], ids(t.P), ids(t.M), t.S[p], t.Q[p], [t.T[k] for k in p], t.V[p],
                [t.N[k] for k in p], t.J[p])


@pytest.mark.parametrize("kind", ALL)
def test_few_folded_faces(kind):
    V, F, _ = adaptive_mesh(ALL[kind](), 3)
    assert bad_edges(F) == 0
    assert folded(V, F) < .015 * len(F)


@pytest.mark.parametrize("kind", ALL)
def test_skin_does_not_leave_the_spheres(kind):
    """Abrir pliegues no puede deformar la figura: ni hundir el torso ni cerrar la boca."""
    t = ALL[kind]()
    V, _, own = adaptive_mesh(t, 3)
    skin = t.V[own] != 2            # las piezas sueltas no forman parte de la piel
    V, own = V[skin], own[skin]
    near = _Envelope(t)
    far = np.abs(near.nearest(V, own)[0]) / near.size[own]
    assert np.percentile(far, 99) < .06 and (far > .1).mean() < .01


@pytest.mark.parametrize("kind", ALL)
def test_skin_keeps_the_volume(kind):
    """Sin cuencas la caja es más sencilla: ninguna cara puede hundirse en la esfera."""
    t = ALL[kind]().only_spheres()
    V, F, _ = adaptive_mesh(t, 3)
    assert .92 < volume(V, F) / real_volume(t) < 1.06


def uncovered(t, V, F):
    """Parte de la superficie de las esferas que no tiene malla cerca."""
    rng, X, size = np.random.default_rng(0), [], []
    for p, i in t.segments():
        u = rng.random((150, 1))
        d = rng.normal(size=(150, 3))
        d /= np.linalg.norm(d, axis=1)[:, None]
        r = t.R[p] * (1 - u) + t.R[i] * u
        X.append(t.C[p] * (1 - u) + t.C[i] * u + d * r)
        size.append(r[:, 0])
    X, size = np.concatenate(X), np.concatenate(size)
    out = np.full(len(X), np.inf)
    for p, i in t.segments():
        for u in np.linspace(0, 1, 12):
            c, r = t.C[p] * (1 - u) + t.C[i] * u, t.R[p] * (1 - u) + t.R[i] * u
            out = np.minimum(out, np.linalg.norm(X - c, axis=1) - r)
    on = out > -.01 * size
    X, size = X[on], size[on]
    P = V[F]
    M = np.concatenate([P.mean(1), V, *((P[:, k] + P[:, k - 1]) / 2 for k in range(4))])
    far = np.array([np.sqrt(((M - x) ** 2).sum(1).min()) for x in X])
    return float((size ** 2 * (far > .25 * size)).sum() / (size ** 2).sum())


@pytest.mark.parametrize("kind", ["HUMAN", "HEROINE", "MUSE", "CROC", "OCTOPUS"])
def test_skin_covers_the_spheres(kind):
    """El volumen no lo ve: una muesca en la cola apenas lo cambia."""
    t = ALL[kind]().only_spheres()
    V, F, _ = adaptive_mesh(t, 3)
    assert uncovered(t, V, F) < .01


def test_branches_get_the_best_cells():
    rng = np.random.default_rng(0)
    for _ in range(200):
        n = int(rng.integers(1, 5))
        cost = rng.random((n, int(rng.integers(n, 7)))).round(1)
        pick, total = _assign(cost)
        assert len(set(pick)) == n
        assert total == pytest.approx(min(sum(cost[k, c] for k, c in enumerate(p))
                                          for p in permutations(range(cost.shape[1]), n)))


def test_a_branch_through_its_sister_goes_on_from_it():
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    a = t.add(0, (.3, 0, 0), .3, True)
    b = t.add(0, (.8, 0, 0), .2, True)
    c = t.add(0, (.3, 0, -.9), .2, True)
    s = _in_line(t)
    assert s.P[b] == a and s.P[t.pair(b)] == t.pair(a)
    assert s.P[c] == 0 and s.is_symmetric() and t.P[b] == 0


def test_random_trees_close_and_are_symmetric():
    for seed in range(60):
        t = random_tree(seed)
        V, F, _ = adaptive_mesh(t, 2)
        assert bad_edges(F) == 0 and np.isfinite(V).all(), seed
        assert max(np.linalg.norm(V - p, axis=1).min() for p in V * (-1, 1, 1)) < 1e-9, seed


def test_rounding_does_not_choose_the_mesh():
    """Entre dos celdas igual de buenas no puede decidir el último decimal."""
    rng = np.random.default_rng(0)
    for seed in range(25):
        t = random_tree(seed)
        V, F, _ = adaptive_mesh(t, 1)
        t.C += rng.normal(size=t.C.shape) * 1e-13
        W, G, _ = adaptive_mesh(t, 1)
        assert np.array_equal(F, G) and np.allclose(V, W, atol=1e-6), seed


@pytest.mark.parametrize("kind", ["WOMAN", "OCTOPUS", "HERO"])
def test_order_of_creation_does_not_matter(kind):
    t = ALL[kind]()
    (V, F, _), (W, G, _) = adaptive_mesh(t, 2), adaptive_mesh(shuffled(t), 2)
    assert len(F) == len(G)
    assert max(np.linalg.norm(W - p, axis=1).min() for p in V) < 1e-6


def test_both_sides_build_the_same():
    """Modelar desde la izquierda da la misma malla que desde la derecha."""
    def build(s):
        t = Tree([(0, 0, 0)], [.3], [-1], [0])
        t.add(0, (0, 0, .9), .2, True)
        for x, z in ((.7, -.3), (.25, -.9)):
            t.add(t.add(0, (s * x, 0, z), .15, True), (s * x * 1.5, 0, z * 1.7), .1, True)
        return adaptive_mesh(t, 3)
    (V, F, _), (W, G, _) = build(1), build(-1)
    assert np.array_equal(F, G) and np.allclose(V, W)


def test_sisters_in_the_same_direction():
    """Dos ramas del mismo lado hacia el mismo sitio ocupan caras distintas."""
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    t.add(0, (0, 0, .9), .2, True)
    t.add(0, (0, 0, -.9), .2, True)
    t.add(0, (.2, 0, 0), .3, True)
    t.add(0, (.6, 0, 0), .2, True)
    assert bad_edges(adaptive_mesh(t, 2)[1]) == 0


@pytest.mark.parametrize("density", [1, 2, 3, 4])
def test_loose_pieces_are_kept(density):
    """Ojos y placas no se funden, pero tampoco desaparecen."""
    t = Tree([(0, 0, 0)], [1.], [-1], [0])
    t.add(0, (0, 0, 1.5), .8, True)
    plain = adaptive_mesh(t, density)
    t.add_volume(1, (.4, -.7, 1.7), .2, True, 2, (1.3, .8, 1))
    V, F, own = adaptive_mesh(t, density)
    eyes = np.flatnonzero(t.V == 2)
    assert len(eyes) == 2 and bad_edges(F) == 0
    assert np.allclose(V[:len(plain[0])], plain[0]), "el resto de la piel no cambia"
    for i in eyes:
        f = F[own[F[:, 0]] == i]
        c = V[f]
        n = np.cross(c[:, 2] - c[:, 0], c[:, 3] - c[:, 1])
        assert len(f) == 6 * 4 ** (density - 1)
        assert (np.einsum('ij,ij->i', n, c.mean(1) - t.C[i]) > 0).all(), "caras hacia fuera"
        on = np.linalg.solve(t.shapes()[i], (V[own == i] - t.C[i]).T)
        assert np.allclose(np.linalg.norm(on, axis=0), 1)
    a, b = (V[own == i] for i in eyes)
    assert np.allclose(sorted(map(tuple, (a * (-1, 1, 1)).round(9))), sorted(map(tuple, b.round(9))))
