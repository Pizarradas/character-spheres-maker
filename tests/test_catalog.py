"""Todo lo que se añade al catálogo pasa por aquí sin escribir pruebas nuevas."""
import numpy as np
import pytest
from body_spheres.anatomy.attach import attach
from body_spheres.anatomy.labels import LABELS
from body_spheres.anatomy.poses import pose
from body_spheres.catalog import animals, characters, mannequins, pieces, structures
from body_spheres.core import bad_edges, clean_skin, mannequin_mesh

FIGURES = {
    **{f"animal-{k}": v[2] for k, v in animals.ANIMALS.items()},
    **{f"structure-{k}": lambda k=k: structures.structured(k) for k in structures.STRUCTURES},
    **{f"bare-{k}": lambda k=k: structures.structured(k, False) for k in structures.STRUCTURES},
    **{f"mannequin-{k}": lambda k=k: mannequins.mannequin(k) for k in mannequins.FIGURES},
    **{f"character-{k}": lambda k=k: characters.character(k) for k in characters.SPECIES},
}


@pytest.mark.parametrize("name", FIGURES)
def test_figure_is_valid(name):
    t = FIGURES[name]()
    assert np.isfinite(t.C).all() and (t.R > 0).all()
    assert (t.P < 0).sum() == 1, "una sola raíz"
    assert set(t.T) <= {*LABELS, ""}, "partes conocidas"
    assert not any(t.V[p] for p in t.P if p >= 0), "un volumen no tiene hijos"
    if name != "animal-SNAKE":
        assert t.is_symmetric()


@pytest.mark.parametrize("name", FIGURES)
def test_skin_closes(name):
    _, faces, bad = clean_skin(FIGURES[name](), 110, .6, 4)
    assert bad == 0 and len(faces) > 500


@pytest.mark.parametrize("kind", mannequins.FIGURES)
def test_mannequin_pieces_close(kind):
    _, faces, groups = mannequin_mesh(mannequins.mannequin(kind), 120, .6, 3)
    assert bad_edges(faces) == 0
    assert len(np.unique(groups)) > 10


@pytest.mark.parametrize("kind", ["MUSE", "TITAN"])
def test_sloped_hip_follows_the_leg(kind):
    """La ingle inclinada deja la pierna en su pieza, también con el muslo levantado."""
    for name in (None, "RUN"):
        t = mannequins.mannequin(kind)
        if name:
            pose(t, name)
        V, F, G = mannequin_mesh(t, 120, .6, 3)
        assert bad_edges(F) == 0
        knees = [i for i in range(len(t)) if t.T[i] == "leg" and t.J[i][0] == 1
                 and t.T[int(t.P[i])] == "leg" and any(t.T[j] == "leg" for j in t.links_from(i))]
        root = V[F[G == G[np.linalg.norm(V[F[:, 0]] - t.C[0], axis=1).argmin()]]].reshape(-1, 3)
        assert len(knees) == 2
        for k in knees:     # la pelvis no se queda con trozos de muslo
            assert np.linalg.norm(root - t.C[k], axis=1).min() > .09


@pytest.mark.parametrize("quick", [False, True])
def test_mannequin_pieces_may_cross_the_middle(quick):
    """Una mano que pasa al otro lado del cuerpo no se queda cortada en x = 0."""
    t = animals.ANIMALS["SPIDER"][2]()
    attach(t, t.T.index("horn"), pieces.builtin()["mitten"][1], True)
    assert t.is_symmetric()
    V, F, _ = mannequin_mesh(t, 60, .6, 4, quick=quick)
    assert F.min() >= 0 and bad_edges(F) == 0 and np.isfinite(V).all()


@pytest.mark.parametrize("table", [structures.STRUCTURES, mannequins.FIGURES])
def test_figures_describe_themselves(table):
    for spec in table.values():
        assert spec["name"] and spec["about"]
