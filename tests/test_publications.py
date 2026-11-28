from datetime import date
from pathlib import Path

from suva.publications import parse_list

LIST = Path(__file__).parent / "fixtures" / "bger" / "2026-04-14.html"


def test_daily_list_has_one_publication_for_each_ruling_link() -> None:
    page = LIST.read_text(encoding="utf-8")
    publications = parse_list(page, date(2026, 4, 14))

    assert len(publications) == page.count("highlight_docid=aza://")
    first = publications[0]
    assert first.case == "4A_447/2025"
    assert first.decided == date(2026, 2, 16)
    assert first.published == date(2026, 4, 14)
    assert first.area == "Vertragsrecht"
    assert first.subject == "Software-Vertrag"
