import pytest

from suva.relevance import is_shortlisted, shortlist_score
from suva.shortlist import bench, evaluate


@pytest.mark.parametrize(
    ("judges", "size"),
    [
        ("Bundesrichter Haag, Präsident, Bundesrichter Kneubühler, Müller, Gerichtsschreiber Vonlanthen.", 3),
        ("Bundesrichterin Koch, Einzelrichterin, Gerichtsschreiber Clément.", 1),
        ("Bundesrichter Herrmann, präsidierendes Mitglied, Gerichtsschreiber Möckli.", 1),
        (
            "Mmes et MM. les Juges fédéraux Moser-Szeless, Présidente, Parrino, Beusch, Bollinger et Berger, "
            "Juge suppléant. Greffière : Mme Perrenoud.",
            5,
        ),
        ("M. le Juge fédéral Chaix, en qualité de Juge unique. Greffier : M. Hausammann.", 1),
        ("Giudici federali Kiss, Giudice presidente, Denys, May Canellas, Cancelliere Piatti.", 3),
        (
            "Bundesrichter Haag, Präsident, Bundesrichter Merz, nebenamtliche Bundesrichterin D. Hänni, "
            "Gerichtsschreiber Dold.",
            3,
        ),
    ],
)
def test_bench_counts_judges_not_roles(judges: str, size: int) -> None:
    assert bench({"judges": judges}) == size


def test_evaluate_ranks_cut_offs_by_f2() -> None:
    scores = {"a": 0.9, "b": 0.8, "c": 0.3, "d": 0.0}
    best = evaluate(scores, {"a", "b"})[0]
    assert (best.threshold, best.recall, best.precision) == (0.8, 1.0, 1.0)


def test_an_invalidity_ruling_with_a_relevance_of_0_6_is_shortlisted() -> None:
    """Its score is 0.15 + 0.5 * 0.6: 0.44999999999999996 as a float, 0.45 on the two decimals of the cut-off."""
    judges = "Bundesrichter Haag, Präsident, Bundesrichter Kneubühler, Müller, Gerichtsschreiber Vonlanthen."
    ruling = {"area": "Invalidenversicherung", "outcome": "dismissed", "judges": judges, "suva_party": False}
    assert is_shortlisted(shortlist_score(ruling, 0.6))
    assert not is_shortlisted(shortlist_score(ruling, 0.58))
