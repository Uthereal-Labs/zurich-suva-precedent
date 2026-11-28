from datetime import date
from pathlib import Path

from suva.data_map import build_map, parse_summary, quarter_of

JUDGEMENTS = Path(__file__).resolve().parents[1] / "judgements"


def test_summary_has_both_languages_author_and_decision_date() -> None:
    summary = parse_summary(JUDGEMENTS / "Export_8C_178_2025.html")

    assert summary.case == "8C_178/2025"
    assert summary.decided == date(2025, 7, 9)
    assert summary.text_de.startswith("Versicherter Direktor")
    assert summary.text_fr.startswith("Assuré directeur")
    assert summary.author.startswith("Lüthi Christophe")


def test_summary_with_plain_text_link_and_no_closing_rule() -> None:
    summary = parse_summary(JUDGEMENTS / "Export_8C_275_2025.html")

    assert summary.case == "8C_275/2025"
    assert summary.decided == date(2025, 12, 1)
    assert summary.author.startswith("Frei Thomas")


def test_map_counts() -> None:
    data = build_map(JUDGEMENTS)

    assert data["counts"] == {
        "summaries": 55,
        "labels": 60,
        "labelled_and_summarised": 32,
        "labelled_only": 28,
        "summarised_only": 23,
    }
    assert [label["title"] for label in data["labels"] if not label["federal"]] == [
        "Entscheid des Kantonsgerichts Basel-Landschaft vom 5. Februar 2026"
    ]


def test_label_quarter_is_the_decision_quarter() -> None:
    data = build_map(JUDGEMENTS)
    quarters = {label["case"]: label["quarter"] for label in data["labels"]}

    for summary in data["summaries"]:
        if summary["labelled"]:
            assert quarters[summary["case"]] == quarter_of(summary["decided"])
