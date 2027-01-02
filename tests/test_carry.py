"""Localizar en la figura anterior cada punto de la nueva."""
import numpy as np
import pytest
from body_spheres.anatomy import poses
from body_spheres.catalog import figures
from body_spheres.core import Tree, adaptive_mesh, bad_edges, pieces_mesh, skin_mesh
from body_spheres.core.carry import Carry, match, undo


def named(t):
    t.U = np.arange(1, len(t) + 1)
    return t


def test_identity_survives_deleting_and_adding():
    t = named(figures.figure("WOMAN"))
    old = t.copy()
    i = next(k for k in range(len(t)) if t.T[k] == 'hand')
    t.delete(i, True)
    new = t.add(0, t.C[0] + (0, .1, 0), .01, True)
    same = match(t, old)
    assert same[new] == -1
    ok = same >= 0
    assert ok.sum() == len(t) - 1 and np.allclose(t.R[ok], old.R[same[ok]])


def test_nothing_moves_if_nothing_changes():
    t = named(figures.figure("MAN"))
    V = adaptive_mesh(t, 2)[0]
    at, M, s, _ = Carry(t, t.copy())(V)
    assert np.allclose(at, V, atol=1e-9) and np.allclose(s, 1)
    D = np.random.default_rng(1).normal(size=V.shape)
    assert np.allclose(undo(M, s, D), D)


@pytest.mark.parametrize("kind", poses.POSES)
def test_points_follow_the_pose(kind):
    """Cada punto cae sobre la piel anterior, y en la misma parte del cuerpo."""
    old = named(figures.figure("WOMAN"))
    new = old.copy()
    poses.pose(new, kind)
    A, _, mine = adaptive_mesh(old, 3)
    B, _, own = adaptive_mesh(new, 2)
    at, _, _, size = Carry(new, old)(B)
    gap = np.linalg.norm(at[:, None].astype(np.float32) - A[None].astype(np.float32), axis=2)
    k = gap.argmin(1)
    assert np.percentile(gap.min(1) / size, 95) < .5
    same = [old.T[a] == new.T[b] for a, b in zip(mine[k], own)]
    assert np.mean(same) > .97


def test_inserted_sphere_falls_between_its_neighbours():
    old = Tree([(0, 0, 0)], [.2], [-1], [0])
    old.add(0, (0, 0, 1), .2, True)
    new = named(old).copy()
    new.insert(1, (0, 0, .5), .2, True)
    P = np.array([(.2, 0, .3), (0, .2, .5), (.2, 0, .8)])
    assert np.allclose(Carry(new, old)(P)[0], P)


def test_longer_and_thicker_limb_keeps_the_place():
    old = Tree([(0, 0, 0)], [.2], [-1], [0])
    old.add(0, (0, 0, 1), .2, True)
    new = named(old).copy()
    new.C[1] *= 2
    new.R[:] = .3
    at = Carry(new, old)(np.array([(.3, 0, 1.)]))[0]
    assert np.allclose(at, (.2, 0, .5))


def _hole(t, host, d):
    c = t.C[host] + np.array(d, float) * t.R[host]
    i = t._append(c, t.R[host] * .5, host, len(t), vol=-1)
    return c, t.R[i]


@pytest.mark.parametrize("case", ["root", "waist", "both", "tip"])
def test_hole_opens_also_by_pieces(case):
    t = Tree([(0, 0, 0)], [1.], [-1], [0])
    a = t.add(0, (0, 0, 2), .7, True)
    host = a if case in ("waist", "tip") else 0
    if case == "waist":
        t.add(a, (0, 0, 4), 1., True)
    if case == "both":
        t.add(0, (0, 0, -2), .8, True)
    c, r = _hole(t, host, (0, -1, 0))
    V, F, _ = pieces_mesh(t, 70)
    assert np.linalg.norm(V - c, axis=1).min() > .9 * r
    assert bad_edges(F) == 0


def _crotch(t, mesh):
    """Altura a la que queda el pliegue entre las dos ramas."""
    V = mesh(t)
    return V[(np.abs(V[:, 0]) < .03) & (np.abs(V[:, 1]) < .03), 2].min()


@pytest.mark.parametrize("mesh", [lambda t: skin_mesh(t, 90)[0],
                                  lambda t: adaptive_mesh(t, 5, web=.4)[0]], ids=["fused", "light"])
def test_fold_is_set_sphere_by_sphere(mesh):
    def legs(fold):
        t = Tree([(0, 0, 0)], [.3], [-1], [0])
        t.add(0, (0, 0, 1), .3, True)
        t.add(0, (.45, 0, -1), .16, True)
        t.F[0] = fold
        return _crotch(t, mesh)
    sharp, same, soft = legs(0), legs(1), legs(2)
    assert soft < same < sharp


def test_fold_travels_with_the_structure():
    from body_spheres.anatomy.attach import extract
    from body_spheres.anatomy.storage import dict_to_figure, figure_to_dict
    t = figures.figure("WOMAN")
    i = next(k for k in range(len(t)) if t.T[k] == 'hand')
    t.F[i] = t.F[t.M[i]] = .25
    assert dict_to_figure(figure_to_dict(t, ())).F[i] == .25
    assert .25 in extract(t, i)['F']
    old = figure_to_dict(t, ())
    del old['F']                    # archivo de una versión anterior
    assert (dict_to_figure(old).F == 1).all()


def _limb(bend):
    """Una pierna con la rodilla en el origen, doblada `bend` grados."""
    a = np.radians(bend)
    t = Tree([(0, 0, 2)], [.3], [-1], [0])
    t.add(0, (0, 0, 0), .25, True)
    t.add(1, (0, 2 * np.sin(a), -2 * np.cos(a)), .2, True)
    return named(t)


@pytest.mark.parametrize("bend", [40, 80, 120, 150])
def test_outside_of_a_bent_joint_stays_on_the_joint(bend):
    """La rótula sigue en la rodilla: su abanico no resbala hacia la pantorrilla."""
    a = np.radians(np.linspace(0, bend, 9))
    P = .25 * np.stack([0 * a, -np.cos(a), -np.sin(a)], 1)
    at = Carry(_limb(bend), _limb(0))(P, P / .25)[0]
    assert np.abs(at[:, 2]).max() < .1 and (at[:, 1] < -.2).all()


def test_limbs_that_touch_are_not_mixed_up():
    """Con las normales, la piel del muslo no se busca en la pantorrilla que lo toca."""
    new = _limb(168)
    P = np.array([(0, .15, 1.)])          # cara de atrás del muslo, ya dentro de la otra
    plain, sure = (Carry(new, _limb(0))(P, N)[0][0] for N in (None, np.array([(0, 1., 0)])))
    assert plain[2] < 0 < sure[2]
