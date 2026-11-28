from suva.trends import evidence_of, suva_result, topic_of

SUVA = "Schweizerische Unfallversicherungsanstalt (Suva), Rechtsabteilung, Luzern"


def test_suva_wins_as_respondent_when_the_appeal_is_dismissed_and_loses_as_appellant() -> None:
    respondent = {"suva_party": True, "outcome": "dismissed", "parties": f"A., Beschwerdeführer, gegen {SUVA}."}
    appellant = respondent | {"parties": f"{SUVA}, Beschwerdeführerin, gegen A., Beschwerdegegner."}

    assert suva_result(respondent) == "win"
    assert suva_result(appellant) == "loss"
    assert suva_result(appellant | {"outcome": "partly_allowed"}) == "partial"


def test_topic_comes_from_the_subject_or_the_statement_of_the_dispute() -> None:
    ruling = {"subject": "Unfallversicherung", "area": "", "text": "Streitig ist der Anspruch auf Taggeld ab 1. Mai."}

    assert topic_of(ruling) == "allowance"


def test_a_rejected_report_has_the_kind_named_around_it() -> None:
    assert evidence_of("Dem Gutachten der MEDAS kommt kein Beweiswert zu.") == (True, "polydisciplinary")
    assert evidence_of("Das Gutachten ist beweiskräftig.") == (True, None)
