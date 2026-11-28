import json
from datetime import date
from pathlib import Path

from suva.rulings import Label, Outcome, label_of, parse_ruling

FIXTURES = Path(__file__).parent / "fixtures" / "rulings"
META = {m["id"]: m for m in map(json.loads, (FIXTURES / "index.jsonl").open(encoding="utf-8"))}


def parse(ruling_id: str):
    return parse_ruling((FIXTURES / f"{ruling_id}.html").read_text(encoding="utf-8"), META[ruling_id])


def test_french_ruling_with_suva_as_party() -> None:
    ruling = parse("CH_BGer_008_8C-178-2025_2025-07-09")

    assert ruling.case == "8C_178/2025"
    assert ruling.decided == date(2025, 7, 9)
    assert ruling.quarter == "2025 Q3"
    assert ruling.chamber == "008"
    assert ruling.subject == "Assurance-accidents (gain assuré)"
    assert ruling.lower_court.startswith("recours contre l'arrêt de la Cour de justice")
    assert ruling.suva_party
    assert ruling.outcome == Outcome.DISMISSED
    assert ruling.laws_cited["UVV"] >= 1
    assert "aza://09-07-2025-8C_178-2025" in ruling.bger_url


def test_german_ruling_without_suva() -> None:
    ruling = parse("CH_BGer_008_8C-23-2025_2025-07-01")

    assert ruling.subject == "Invalidenversicherung"
    assert ruling.lower_court.startswith("Beschwerde gegen das Urteil des Sozialversicherungsgerichts")
    assert not ruling.suva_party
    assert ruling.outcome == Outcome.DISMISSED
    assert ruling.judges.startswith("Bundesrichterin Viscione")


def test_italian_ruling_decided_by_a_single_judge() -> None:
    ruling = parse("CH_BGer_008_8C-326-2025_2025-07-02")

    assert ruling.subject == "Assicurazione contro gli infortuni (presupposto processuale)"
    assert "Helsana" in ruling.parties
    assert ruling.outcome == Outcome.NOT_ENTERED


def test_labels_follow_the_decision_quarter() -> None:
    ruling = parse("CH_BGer_008_8C-178-2025_2025-07-09")

    assert label_of(ruling, relevant=set(), summarised={"8C_178/2025"}) == Label.RELEVANT
    assert label_of(ruling, relevant=set(), summarised=set()) == Label.UNKNOWN


def test_statute_with_full_title_and_sr_number() -> None:
    ruling = parse("CH_BGer_008_8C-470-2025_2026-04-30")

    assert ruling.laws_cited["AVV"] == 1
