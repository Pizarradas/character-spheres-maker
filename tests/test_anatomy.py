import numpy as np
import pytest
from body_spheres.anatomy import attach, poses, proportions, skeleton
from body_spheres.anatomy.volumes import add_muscles
from body_spheres.catalog import characters, figures, humanoid, mannequins, pieces
from body_spheres.core import Tree

BODIES = {
    "humanoid": humanoid.humanoid,
    **{k: lambda k=k: figures.figure(k) for k in ("WOMAN", "MAN")},
    **{k: lambda k=k: mannequins.mannequin(k) for k in mannequins.FIGURES},
}


@pytest.fixture(params=BODIES, ids=str)
def body(request):
    return BODIES[request.param]()


def limb(t, tag):
    return next(r for r in skeleton.part_runs(t, tag) if t.C[r[-1]][0] > 0)


@pytest.mark.parametrize("tag", ["arm", "leg"])
def test_limb_bends_at_the_joint(body, tag):
    pivots = skeleton.joints(body)
    run = limb(body, tag)
    middle = [i for i in run[1:-1] if pivots[i]]
    assert len(middle) == 1, "un solo codo o rodilla"
    for i in run[1:]:
        pulled = skeleton.handle(body, i, pivots)
        pivot = int(body.P[pulled])
        assert pivot == (run[0] if run.index(i) <= run.index(middle[0]) else middle[0])


def test_volumes_follow_the_structure():
    t = figures.figure("MAN")
    add_muscles(t)
    volumes = np.flatnonzero(t.V)
    hosts = t.P[volumes]
    before = np.linalg.norm(t.C[volumes] - t.C[hosts], axis=1)
    t.rotate(limb(t, "arm")[1], (1, 0, 0), 1.0, True)
    t.rotate(limb(t, "leg")[1], (1, 0, 0), -1.0, True)
    assert np.allclose(np.linalg.norm(t.C[volumes] - t.C[hosts], axis=1), before)


@pytest.mark.parametrize("name", poses.POSES)
def test_poses_keep_lengths_and_floor(body, name, lengths):
    before = lengths(body)
    floor = body.bounds()[0][2]
    assert poses.pose(body, name)
    assert np.allclose(lengths(body), before)
    assert body.bounds()[0][2] == pytest.approx(floor)


def other_side_first(t, seed):
    """La misma figura, con algunas parejas creadas desde el otro lado."""
    p, r = np.arange(len(t)), np.random.default_rng(seed)
    for i in range(len(t)):
        j = t.pair(i)
        if j > i and r.random() < .5:
            p[i], p[j] = j, i
    new = np.argsort(p)
    ids = lambda x: [int(new[k]) if k >= 0 else -1 for k in x[p]]
    return Tree(t.C[p], t.R[p], ids(t.P), ids(t.M), t.S[p], t.Q[p], [t.T[k] for k in p], t.V[p],
                [t.N[k] for k in p], t.J[p]), p


POSED = {**{k: lambda k=k: figures.figure(k) for k in ("WOMAN", "BEAST")},
         "TITAN": lambda: mannequins.mannequin("TITAN"),
         **{k: lambda k=k: characters.character(k) for k in ("CROC", "MONKEY")}}


@pytest.mark.parametrize("name", poses.POSES)
@pytest.mark.parametrize("kind", POSED)
def test_pose_twice_is_the_same(kind, name):
    t = POSED[kind]()
    poses.pose(t, name)
    once = t.C.copy()
    poses.pose(t, name)
    assert np.allclose(t.C, once, atol=1e-7)
    poses.pose(t, "GUARD")
    poses.pose(t, name)
    assert np.allclose(t.C, once, atol=1e-7), "depende de la pose anterior"


@pytest.mark.parametrize("name", poses.POSES)
def test_pose_does_not_depend_on_the_side_modelled_first(name):
    a = figures.figure("WOMAN")
    b, p = other_side_first(a, 3)
    poses.pose(a, name)
    poses.pose(b, name)
    assert np.allclose(b.C, a.C[p])
    assert (b.sides() == a.sides()[p]).all()


def test_muscles_do_not_depend_on_the_side_modelled_first():
    a = mannequins.mannequin("HERO")
    b, _ = other_side_first(a, 1)
    add_muscles(a)
    add_muscles(b)
    assert len(a) == len(b)


def test_a_limb_stays_on_its_side():
    t = Tree([(0, 0, 0)], [.3], [-1], [0])
    a = t.add(0, (.5, 0, 0), .15, True)
    b = t.add(t.pair(a), (-.9, 0, 0), .12, True)       # sigue desde el otro lado
    c = t.add(b, (.2, -.5, 0), .1, True)               # y cruza el centro
    assert t.sides()[[0, a, t.pair(a), b, c, t.pair(c)]].tolist() == [0, 1, -1, -1, -1, 1]


@pytest.mark.parametrize("kind", ["BEAR", "CROC", "RABBIT"])
def test_the_spine_does_not_turn_aside(kind):
    t = characters.character(kind)
    for tag in ("torso", "head"):
        for run in skeleton.part_runs(t, tag):
            if t.is_central(run[0]) and t.is_central(run[1]):
                assert all(t.is_central(i) for i in run)


def test_body_types_round_trip():
    t = humanoid.humanoid()
    before = t.copy()
    for _, _, values in proportions.TYPES.values():
        for key, f in values.items():
            proportions.apply_proportion(t, key, f)
        for key, f in reversed(values.items()):
            proportions.apply_proportion(t, key, 1 / f)
    assert np.allclose(t.R, before.R)


@pytest.mark.parametrize("name", pieces.builtin())
def test_builtin_pieces_stay_symmetric(name):
    t = humanoid.humanoid()
    part = pieces.builtin()[name][1]
    host = {"hand": "arm", "foot": "leg", "head": "neck", "tail": "torso"}.get(part["tag"], "head")
    target = t.T.index(part["tag"]) if part["tag"] in t.T else t.T.index(host)
    attach.attach(t, target, part, True)
    assert t.is_symmetric()


def test_replacing_a_hand_keeps_its_reach():
    t = humanoid.humanoid()
    own = attach.extract(t, t.T.index("hand"))
    proportions.apply_proportion(t, "hands", 1.5)
    ids = [i for i in range(len(t)) if t.T[i] == "hand"]
    before = t.bounds(ids)
    attach.attach(t, ids[0], own, True)
    after = t.bounds([i for i in range(len(t)) if t.T[i] == "hand"])
    assert np.allclose(before, after, atol=2e-3)
