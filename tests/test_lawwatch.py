import json
from datetime import date
from pathlib import Path

from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from suva import lawwatch
from suva.db.schema import LawChange, LawVersion, ParliamentItem
from suva.lawwatch import Refresh, diff_versions, parse_version

FIXTURES = Path(__file__).parent / "fixtures"
UVG = "https://fedlex.data.admin.ch/eli/cc/1982/1676_1676_1676"
TODAY = date(2026, 11, 28)


def xml(name: str) -> bytes:
    return (FIXTURES / f"fedlex-uvg-art6-{name}.xml").read_bytes()


def test_the_diff_compares_two_versions_paragraph_by_paragraph_in_both_languages() -> None:
    _, _, before = parse_version(xml("de"), xml("fr"))
    title_de, title_fr, after = parse_version(xml("de-next"), xml("fr-next"))
    changes = diff_versions(before, after)

    assert (title_de, title_fr) == (
        "Bundesgesetz über die Unfallversicherung",
        "Loi fédérale sur l\u2019assurance-accidents",
    )
    assert [(c.article, c.paragraph, c.kind) for c in changes] == [
        ("6", "3", "changed"),
        ("6", "2", "removed"),
        ("6a", "1", "added"),
    ]
    changed, removed, added = changes
    assert "der versicherten Person" in changed.de_after and "Verunfallten" in changed.de_before
    assert "personne assurée" in changed.fr_after
    assert removed.de_before.startswith("Die Versicherung erbringt") and removed.de_after == removed.fr_after == ""
    assert added.de_before == "" and "intégrité sexuelle" in added.fr_after


class FakeSources:
    """Fedlex and the Federal Assembly without the network: the listed UVG versions and one business item."""

    def __init__(self, versions: dict[str, str]) -> None:
        self.versions = versions  # version date → fixture suffix
        self.urls: list[str] = []

    def __call__(self, url: str, accept: str | None) -> bytes:
        self.urls.append(url)
        if url.startswith(lawwatch.SPARQL_URL):
            rows = [
                {
                    "act": {"value": UVG},
                    "date": {"value": version},
                    "language": {"value": f"{lawwatch.LANGUAGE_URI}{code}"},
                    "file": {"value": f"https://files.test/{version}/{language}"},
                }
                for version in self.versions
                for language, code in (("de", "DEU"), ("fr", "FRA"))
            ]
            return json.dumps({"results": {"bindings": rows}}).encode()
        if url.startswith(lawwatch.ODATA_URL):
            french = "Language+eq+%27FR%27" in url
            row = {
                "ID": 20260093,
                "BusinessShortNumber": "26.093",
                "BusinessType": 1,
                "Title": "Loi fédérale sur l\u2019assurance-accidents"
                if french
                else "Bundesgesetz über die Unfallversicherung",
                "SubmittedText": None if french else "<p>Änderung des UVG.</p>",
                "BusinessStatusText": "Déposé" if french else "Eingereicht",
                "SubmissionDate": "/Date(1795564800000)/",
            }
            return json.dumps({"d": [row]}).encode()
        version, language = url.removeprefix("https://files.test/").split("/")
        suffix = self.versions[version]
        return xml(f"{language}{suffix}")

    def downloads(self) -> list[str]:
        return [url for url in self.urls if url.startswith("https://files.test/")]


def test_a_refresh_without_a_new_version_downloads_no_law_text(db: Engine) -> None:
    # 2024-01-01 is older than two years: it is the base of the history, without changes of its own.
    sources = FakeSources({"2024-01-01": "", "2026-01-01": "-next"})
    first = Refresh(db, fetch=sources, today=TODAY)
    first.run()
    assert (first.queries, first.downloads) == (3, 4)  # versions, business (DE), business (FR)

    sources.urls.clear()
    second = Refresh(db, fetch=sources, today=TODAY)
    second.run()
    assert (second.downloads, sources.downloads()) == (0, [])

    with Session(db) as session:
        assert session.scalars(select(LawVersion.version)).all() == [date(2024, 1, 1), date(2026, 1, 1)]
        assert {c.version for c in session.scalars(select(LawChange))} == {date(2026, 1, 1)}
        [item] = session.scalars(select(ParliamentItem)).all()
    assert (item.kind, item.acts, item.title_fr, item.submitted) == (
        "bill",
        ["UVG"],
        "Loi fédérale sur l\u2019assurance-accidents",
        date(2026, 11, 25),
    )
