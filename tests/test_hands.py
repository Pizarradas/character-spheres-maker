"""La mano de las figuras de esferas."""
import numpy as np
import pytest
from body_spheres.anatomy.attach import extract
from body_spheres.catalog import figures, pieces
from body_spheres.core import adaptive_mesh, bad_edges

KINDS = list(figures.BODIES)


def hand(t):
    """Muñeca, esferas de la palma, dedos (del índice al meñique) y pulgar del lado +X."""
    ids = [i for i in range(len(t)) if t.T[i] == 'hand' and t.C[i][0] > 0]
    root, wrist = ids[0], t.P[ids[0]]

    def chain(i):
        out = [i]
        while (kids := [k for k in ids if t.P[k] == out[-1]]):
            out.append(kids[0])
        return out
    palm = next(k for k in ids if t.P[k] == root and sum(t.P[j] == k for j in ids) > 1)
    thumb = next(k for k in ids if t.P[k] == root and k != palm)
    fingers = sorted((chain(k) for k in ids if t.P[k] == palm), key=lambda c: t.C[c[0]][1])
    return wrist, (root, palm), fingers, chain(thumb)


@pytest.mark.parametrize("kind", KINDS)
def test_one_sphere_per_joint(kind):
    _, _, fingers, thumb = hand(figures.figure(kind))
    assert [len(f) for f in fingers] == [4] * 4 and len(thumb) == 4


@pytest.mark.parametrize("kind", KINDS)
def test_proportions(kind):
    t = figures.figure(kind)
    wrist, _, fingers, thumb = hand(t)
    reach = [np.linalg.norm(t.C[f[-1]] - t.C[wrist]) for f in fingers]
    assert np.argmax(reach) == 1 and np.argmin(reach) == 3, "el corazón es el más largo"
    long = np.linalg.norm(t.C[fingers[1][-1]] - t.C[fingers[1][0]])
    assert .42 < long / reach[1] < .58, "el dedo corazón mide la mitad de la mano"
    assert np.linalg.norm(t.C[thumb[-1]] - t.C[wrist]) < .8 * reach[0]
    for f in [*fingers, thumb]:
        assert (np.diff(t.R[f][-3:]) < 0).all(), "los dedos se afinan hacia la yema"


@pytest.mark.parametrize("kind", KINDS)
def test_knuckles_make_an_arch(kind):
    t = figures.figure(kind)
    wrist, _, fingers, _ = hand(t)
    far = [np.linalg.norm(t.C[f[0]] - t.C[wrist]) for f in fingers]
    assert np.argmax(far) == 1 and np.argmin(far) == 3


@pytest.mark.parametrize("density", [1, 2, 3])
def test_light_skin_is_closed(density):
    _, F, _ = adaptive_mesh(figures.figure("WOMAN"), density, web=.4)
    assert bad_edges(F) == 0


def test_piece_is_the_same_hand():
    t = figures.figure("WOMAN")
    assert np.allclose(pieces.builtin()["hand5"][1]["C"], extract(t, t.T.index('hand'))["C"])


@pytest.mark.blender
@pytest.mark.parametrize("kind", KINDS)
def test_skin_barely_crosses_itself(kind):
    """Con la mano anterior eran 104, 76 y 85 caras."""
    from mathutils.bvhtree import BVHTree
    t = figures.figure(kind)
    wrist, *_ = hand(t)
    mine = np.array([i == wrist or t.T[i] == 'hand' and t.C[i][0] > 0 for i in range(len(t))])
    V, F, own = adaptive_mesh(t, 3, web=.4)
    F = F[mine[own[F]].all(1)]
    tris = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]).tolist()
    tree = BVHTree.FromPolygons((V * 50).tolist(), tris)
    crossed = {a for a, b in tree.overlap(tree) if a < b and not set(tris[a]) & set(tris[b])}
    assert len(crossed) < 60
