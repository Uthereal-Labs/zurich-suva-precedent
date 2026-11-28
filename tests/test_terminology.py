from pathlib import Path

import pytest

from suva.terminology.acts import parse_norm
from suva.terminology.align import AlignedTerm, ConceptContext, Usage
from suva.terminology.base import TermBase
from suva.terminology.laws import LawArticle, LawSide, parse_articles
from suva.terminology.mine import HouseTerm, SummaryPair, TermPair, verified

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    ("citation", "act", "article", "paragraphs", "letter"),
    [
        ("Art. 6 Abs. 2 UVG", "UVG", "6", ["2"], None),
        ("art. 6 al. 2 LAA", "UVG", "6", ["2"], None),
        ("Art. 42 Abs. 1 und 2 BGG", "BGG", "42", ["1", "2"], None),
        ("Art. 61 lit. c ATSG", "ATSG", "61", [], "c"),
        ("Art. 6a IVG", "IVG", "6a", [], None),
        ("art. 17 cpv. 1 LPGA", "ATSG", "17", ["1"], None),
        ("Art. 28 Abs. 1bis IVG", "IVG", "28", ["1bis"], None),
        ("art. 29 al. 2 Cst.", "BV", "29", ["2"], None),
    ],
)
def test_parse_norm_resolves_every_language_to_one_act(
    citation: str, act: str, article: str, paragraphs: list[str], letter: str | None
) -> None:
    ref = parse_norm(citation)
    assert ref is not None
    assert (ref.act, ref.article, ref.paragraphs, ref.letter) == (act, article, paragraphs, letter)


def test_parse_norm_cites_in_each_language() -> None:
    ref = parse_norm("Art. 42 Abs. 1 und 2 BGG")
    assert ref is not None
    assert (ref.cite("de"), ref.cite("fr")) == ("Art. 42 Abs. 1 und 2 BGG", "art. 42 al. 1 et 2 LTF")


def test_parse_norm_skips_other_acts() -> None:
    assert parse_norm("Art. 8 ZGB") is None


def test_parse_articles_aligns_paragraphs_without_footnotes() -> None:
    de = parse_articles((FIXTURES / "fedlex-uvg-art6-de.xml").read_bytes())["6"]
    fr = parse_articles((FIXTURES / "fedlex-uvg-art6-fr.xml").read_bytes())["6"]
    assert (de.heading, fr.heading) == ("Allgemeines", "Généralités")
    assert de.paragraphs.keys() == fr.paragraphs.keys()
    assert "c. Meniskusrisse;" in de.paragraphs["2"]
    assert "c. les déchirures du ménisque;" in fr.paragraphs["2"]
    assert "AS " not in de.paragraphs["2"] and "RO " not in fr.paragraphs["2"]


def test_mined_pair_needs_both_terms_in_their_texts() -> None:
    summary = SummaryPair(case="8C_1/2025", text_de="Die Vorinstanz wies ab.", text_fr="Les premiers juges ont rejeté.")
    assert verified(TermPair(de="Vorinstanz", fr="premiers juges", kind="court"), summary)
    assert not verified(TermPair(de="Vorinstanz", fr="cour cantonale", kind="court"), summary)


def test_sheet_prefers_house_terms_and_cites_the_paragraph() -> None:
    de = parse_articles((FIXTURES / "fedlex-uvg-art6-de.xml").read_bytes())["6"]
    fr = parse_articles((FIXTURES / "fedlex-uvg-art6-fr.xml").read_bytes())["6"]
    base = TermBase(
        laws=[LawArticle(act="UVG", article="6", version="2026-01-01", de=de, fr=fr)],
        house=[
            HouseTerm(de="Listenverletzung", fr="lésion de la liste", kind="concept", count=2, cases=["8C_224/2025"])
        ],
        aligned=[
            AlignedTerm(
                concept="Listenverletzung",
                de="Listenverletzung",
                fr="lésion figurant dans la liste",
                evidence_de="rulings",
                evidence_fr="rulings",
                cases=["8C_1/2026"],
            )
        ],
        rulings={"de": [], "fr": []},
    )
    sheet = base.sheet(["Art. 6 Abs. 2 UVG"], ["Listenverletzung"])
    assert [(t.fr, t.source) for t in sheet.terms] == [("lésion de la liste", "suva")]
    assert sheet.articles[0].citation_fr == "art. 6 al. 2 LAA"
    assert sheet.articles[0].text_fr.startswith("assurance alloue aussi ses prestations", 2)


def test_usage_gate_rejects_empty_terms() -> None:
    usage = Usage([{"text": "Die Hilflosigkeit ist zu prüfen.", "language": "de"}] * 3, [])
    context = ConceptContext(concept="Hilflosigkeit", claim="", articles=[])
    assert usage.evidence("Hilflosigkeit", "de", context) == "rulings"
    assert usage.evidence("", "de", context) is None


def test_cited_text_gives_the_cited_letter_or_the_whole_article() -> None:
    side = LawSide(
        heading="",
        paragraphs={
            "1": "Das Verfahren hat folgenden Anforderungen zu genügen: a. Es ist einfach. b. Es ist rasch.",
            "2": "Die Kosten trägt nach al. 1 der Kanton.",
        },
    )
    letter, whole = parse_norm("Art. 61 Abs. 1 lit. b ATSG"), parse_norm("Art. 61 ATSG")
    assert letter is not None and whole is not None
    assert side.cited(letter) == "Das Verfahren hat folgenden Anforderungen zu genügen: b. Es ist rasch."
    assert side.cited(whole).endswith("Die Kosten trägt nach al. 1 der Kanton.")
