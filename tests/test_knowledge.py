from pathlib import Path

from suva.knowledge.grounding import ground_quote
from suva.knowledge.source import Section, split_ruling

FIXTURES = Path(__file__).parent / "fixtures" / "rulings"


def _paragraphs(ruling_id: str):
    from suva.data_map import html_text

    page = (FIXTURES / f"{ruling_id}.html").read_text(encoding="utf-8")
    return split_ruling("\n".join(html_text(part) for part in page.split('<div class="para">')[1:]))


def test_considerations_carry_their_number_and_the_operative_part_is_separate() -> None:
    paragraphs = _paragraphs("CH_BGer_008_8C-178-2025_2025-07-09")
    sections = {p.section for p in paragraphs}
    considerations = [p for p in paragraphs if p.section is Section.CONSIDERATIONS]

    assert {Section.HEADER, Section.FACTS, Section.CONSIDERATIONS, Section.OPERATIVE} <= sections
    assert all(p.number for p in considerations)
    assert considerations[0].reference.startswith("E. 1")
    assert any(p.text.startswith("Le recours est rejeté") for p in paragraphs if p.section is Section.OPERATIVE)


def test_exact_quote_is_kept() -> None:
    paragraph = "Das Bundesgericht wendet das Recht von Amtes wegen an. Es ist nicht gebunden."

    assert ground_quote("wendet das Recht  von Amtes wegen an.", paragraph) == (
        "wendet das Recht von Amtes wegen an.",
        True,
    )


def test_quote_without_an_inline_citation_snaps_to_the_source_span() -> None:
    rule = (
        "Auf ein im Verfahren nach Art. 44 ATSG eingeholtes Gutachten externer Spezialärzte, das den praxisgemässen "
        "Anforderungen entspricht, ist abzustellen{}, solange nicht konkrete Indizien gegen die Zuverlässigkeit der "
        "Expertise sprechen und die Einwände der versicherten Person keine anderen Schlüsse nahelegen."
    )
    paragraph = rule.format(" ( BGE 135 V 465 E. 4.4 )")
    quote = rule.format("")

    span, exact = ground_quote(quote, paragraph) or ("", True)

    assert not exact
    assert span == paragraph


def test_invented_quote_is_rejected() -> None:
    assert ground_quote("Die Rente wird verdoppelt.", "Das Bundesgericht wendet das Recht von Amtes wegen an.") is None
