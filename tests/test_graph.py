from suva.graph.base import GraphBase
from suva.graph.build import GraphHolding, GraphRuling, Link, holding
from suva.graph.leading import LeadingCase, parse_leading

PUBLISHED = {"8C_104/2024": "BGE 151 V 66"}


def test_parse_leading_reads_docket_date_norms_and_change() -> None:
    meta = {
        "reference": ["BGE 151 V 66"],
        "language": "de",
        "abstract": {
            "de": "Regeste Art. 7 ATSG in der ab 1. Januar 2021 geltenden Fassung; Art. 4 Abs. 1 IVG; Adipositas. Änderung der Rechtsprechung."
        },
    }
    text = "151 V 66 Urteil der IV. öffentlich-rechtlichen Abteilung 8C_104/2024 vom 3. Februar 2025 Regeste …"
    case = parse_leading(meta, text)
    assert case is not None
    assert (case.docket, case.decided, case.change) == ("8C_104/2024", "2025-02-03", True)
    assert case.norms == ["Art. 7 ATSG", "Art. 4 Abs. 1 IVG"]


def test_holding_keeps_only_cited_links_with_canonical_targets() -> None:
    ruling = {"case": "8C_107/2026", "decided": "2026-03-01"}
    raw = {
        "reference": "E. 5",
        "text": "…",
        "status": "changed",
        "norms": ["art. 7 LPGA"],
        "concepts": [],
        "precedents": [
            {"citation": "Urteil 8C_104/2024 E. 6", "relation": "departs"},
            {"citation": "ATF 141 V 281 consid. 4", "relation": "confirms"},
            {"citation": "BGE 150 V 1", "relation": "confirms"},  # not in the text
        ],
    }
    cited = {"BGE 151 V 66", "BGE 141 V 281"}
    result = holding(ruling, raw, PUBLISHED, cited)
    assert [(link.target, link.relation) for link in result.links] == [
        ("BGE 151 V 66", "departs"),
        ("BGE 141 V 281", "confirms"),
    ]
    assert result.norms == ["Art. 7 ATSG"]


def graph() -> GraphBase:
    def node(case: str, decided: str) -> GraphRuling:
        return GraphRuling(
            case=case,
            decided=decided,
            chamber="008",
            language="de",
            subject="Unfallversicherung",
            outcome="dismissed",
            bench=3,
            suva_party=False,
            label="unknown",
            bge=None,
        )

    def rule(case: str, decided: str, norm: str, links: list[Link]) -> GraphHolding:
        return GraphHolding(
            case=case,
            decided=decided,
            reference="E. 4",
            text="Unfallähnliche Körperschädigung",
            status="restated",
            norms=[norm],
            concepts=[],
            links=links,
        )

    leading = LeadingCase(
        bge="BGE 146 V 51",
        volume=146,
        part="V",
        page=51,
        decided="2020-01-24",
        docket="8C_22/2019",
        language="de",
        headnote={"de": "Art. 6 Abs. 2 UVG"},
        norms=["Art. 6 Abs. 2 UVG"],
        change=False,
        refinement=False,
    )
    return GraphBase(
        rulings={"8C_1/2021": node("8C_1/2021", "2021-05-01"), "8C_9/2025": node("8C_9/2025", "2025-05-01")},
        leading={leading.bge: leading},
        holdings=[
            rule(
                "8C_1/2021", "2021-05-01", "Art. 6 Abs. 2 lit. b UVG", [Link(target=leading.bge, relation="confirms")]
            ),
            rule("8C_9/2025", "2025-05-01", "Art. 6 Abs. 1 UVG", [Link(target=leading.bge, relation="departs")]),
        ],
    )


def test_line_groups_by_article_and_hides_later_case_law() -> None:
    line = graph().line("Art. 6 Abs. 2 UVG", before="2024-01-01")
    assert [v.bge for v in line.leading] == ["BGE 146 V 51"]
    assert [h.case for h in line.holdings] == ["8C_1/2021"]
    assert [h.case for h in graph().cited_by("BGE 146 V 51", before="2025-12-31")] == ["8C_1/2021", "8C_9/2025"]
