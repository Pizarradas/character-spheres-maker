import numpy as np
import pytest
from body_spheres.anatomy import attach, poses, proportions, skeleton
from body_spheres.anatomy.volumes import add_muscles
from body_spheres.catalog import figures, humanoid, mannequins, pieces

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
    proportions.apply_proportion(t, "hands", 1.5)
    ids = [i for i in range(len(t)) if t.T[i] == "hand"]
    before = t.bounds(ids)
    attach.attach(t, ids[0], pieces.builtin()["hand5"][1], True)
    after = t.bounds([i for i in range(len(t)) if t.T[i] == "hand"])
    assert np.allclose(before, after, atol=2e-3)
