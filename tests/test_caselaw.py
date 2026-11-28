from suva.caselaw import signals_of, wording_signals
from suva.graph.movement import HoldingVerdict, Verdict
from suva.knowledge.source import Paragraph, Section


def considerations(*texts: str) -> list[Paragraph]:
    return [
        Paragraph(id=f"p{i}", section=Section.CONSIDERATIONS, number=f"{i}.1", text=t) for i, t in enumerate(texts, 1)
    ]


def test_a_refused_change_of_case_law_is_a_confirmation() -> None:
    text = "Stichhaltige Gründe für eine Praxisänderung sind nicht ersichtlich. Die Beschwerde ist abzuweisen."
    [signal] = wording_signals(considerations(text))

    assert (signal.kind, signal.reference) == ("confirm", "E. 1.1")
    assert signal.quote.startswith("Stichhaltige Gründe")


def test_the_signals_join_the_wording_the_bge_star_and_the_novelty_strongest_first() -> None:
    wording = wording_signals(considerations("Die Rechtsprechung wird damit präzisiert."))
    signals = signals_of(wording, "Unfallversicherung*", "changed", None)

    assert [(s.kind, s.source) for s in signals] == [
        ("change", "knowledge"),
        ("specify", "wording"),
        ("leading", "bge"),
    ]


def test_the_movement_check_gives_the_words_and_the_precedents_of_a_change() -> None:
    def holding(reference: str, verdict: Verdict, precedent: str) -> HoldingVerdict:
        return HoldingVerdict(reference=reference, verdict=verdict, precedents=[precedent], explanation=f"{verdict}.")

    restates = [holding("E. 1.1", "restates", "BGE 140 V 1")]
    [signal] = signals_of([], "Unfallversicherung", "changed", restates)
    assert (signal.kind, signal.quote, signal.source) == ("change", "", "knowledge")

    [signal] = signals_of([], "Unfallversicherung", "changed", [*restates, holding("E. 4", "refines", "BGE 145 V 2")])
    assert (signal.kind, signal.reference, signal.quote, signal.precedents, signal.source) == (
        "change",
        "E. 4",
        "refines.",
        ["BGE 145 V 2"],
        "movement",
    )
    assert signals_of([], "Unfallversicherung", None, [holding("E. 4", "departs", "BGE 145 V 2")]) == []

    wording = wording_signals(considerations("Die Rechtsprechung wird damit präzisiert."))
    [signal] = signals_of(wording, "Unfallversicherung", None, restates)
    assert (signal.kind, signal.source, signal.precedents) == ("specify", "wording", ["BGE 140 V 1"])
