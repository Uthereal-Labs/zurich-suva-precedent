"""Graph build: one file of rulings and one of holdings with their typed links to precedents.

DETAILS >>>
Holdings come from two sources with the same shape: the relations agent for the history (suva.graph.relations,
2020 to mid-2025) and the principal claims of the Knowledge objects for the corpus (suva.knowledge, from 2025 Q3).
A link keeps only a citation that occurs in the text of the ruling (the agent sometimes names a precedent that the
ruling does not cite), and its target is canonical: "BGE 141 V 9" for a leading case, also when the ruling cites the
docket of the original ruling, else the docket ("8C_123/2024"). Norms are in German citation form when
suva.terminology.acts resolves them.

Usage: python -m suva.graph.build data/graph
"""

import argparse
import json
import re
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel

from suva.knowledge.models import Status
from suva.knowledge.source import split_ruling
from suva.shortlist import bench
from suva.terminology.acts import parse_norm

BGE_RE: Final = re.compile(r"\b(?:BGE|ATF|DTF)\s+(\d{1,3})\s+([IV]+[ab]?)\s+(\d+)")
DOCKET_RE: Final = re.compile(r"\b\d{1,2}[A-Z]_\d+/\d{4}\b")


class Link(BaseModel):
    target: str  # "BGE 141 V 9" or "8C_123/2024"
    relation: Literal["cites", "confirms", "specifies", "departs"]


class GraphHolding(BaseModel):
    case: str
    decided: str
    reference: str
    text: str
    status: Status
    norms: list[str]
    concepts: list[str]
    links: list[Link]


class GraphRuling(BaseModel):
    case: str
    decided: str
    chamber: str
    language: str
    subject: str
    outcome: str
    bench: int
    suva_party: bool
    label: str  # Suva's label: relevant, not_relevant, or unknown (history)
    bge: str | None  # the leading case that publishes the ruling


def canonical(citation: str, published: dict[str, str]) -> str | None:
    """The target of a citation: the BGE number, or the docket (the BGE number when the docket is published)."""
    if match := BGE_RE.search(citation):
        return f"BGE {match[1]} {match[2]} {match[3]}"
    if match := DOCKET_RE.search(citation):
        return published.get(match[0], match[0])
    return None


def cited_targets(text: str, published: dict[str, str]) -> set[str]:
    bges = {f"BGE {m[1]} {m[2]} {m[3]}" for m in BGE_RE.finditer(text)}
    return bges | {published.get(docket, docket) for docket in DOCKET_RE.findall(text)}


def german_norm(norm: str) -> str:
    return ref.cite("de") if (ref := parse_norm(norm)) else norm


def holding(ruling: dict, raw: dict, published: dict[str, str], cited: set[str]) -> GraphHolding:
    links, seen = [], set()
    for precedent in raw["precedents"]:
        target = canonical(precedent["citation"], published)
        if target and target in cited and target != published.get(ruling["case"]) and target not in seen:
            seen.add(target)
            links.append(Link(target=target, relation=precedent["relation"]))
    return GraphHolding(
        case=ruling["case"],
        decided=ruling["decided"],
        reference=raw["reference"],
        text=raw["text"],
        status=raw["status"],
        norms=[german_norm(n) for n in raw["norms"]],
        concepts=raw["concepts"],
        links=links,
    )


def corpus_holdings(ruling: dict, extraction: dict) -> list[dict]:
    """The principal claims of a corpus ruling in the shape of the relations agent."""
    references = {p.id: p.reference for p in split_ruling(ruling["text"])}
    principal = set(extraction["contribution"]["principal"])
    return [
        {
            "reference": references.get(claim["quotes"][0]["paragraph"], ""),
            "text": claim["text"],
            "status": claim["rule"]["status"],
            "norms": claim["rule"]["norms"],
            "concepts": claim["rule"]["concepts"],
            "precedents": claim["rule"]["precedents"],
        }
        for claim in extraction["claims"]
        if claim["id"] in principal and claim["rule"]
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()

    def read(path: str) -> list[dict]:
        return [json.loads(line) for line in Path(path).open(encoding="utf-8")]

    published = {c["docket"]: c["bge"] for c in read("data/graph/leading.jsonl") if c["docket"]}
    rulings = {r["case"]: r for r in read("data/history/rulings.jsonl")}
    rulings |= {r["case"]: r for r in read("data/rulings/rulings.jsonl") if r["case"][:3] in ("8C_", "9C_")}
    raw = {r["case"]: r["holdings"] for r in read(str(args.out / "relations.jsonl"))}
    raw |= {
        e["case"]: corpus_holdings(rulings[e["case"]], e)
        for e in read("data/knowledge/extractions.jsonl")
        if e["case"] in rulings
    }
    holdings, nodes = [], []
    for case, ruling in sorted(rulings.items(), key=lambda item: item[1]["decided"]):
        nodes.append(
            GraphRuling(
                case=case,
                decided=ruling["decided"],
                chamber=ruling["chamber"],
                language=ruling["language"],
                subject=ruling["subject"],
                outcome=ruling["outcome"],
                bench=bench(ruling),
                suva_party=ruling["suva_party"],
                label=ruling["label"],
                bge=published.get(case),
            )
        )
        cited = cited_targets(ruling["text"], published)
        holdings += [holding(ruling, h, published, cited) for h in raw.get(case, [])]
    args.out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("rulings", nodes), ("holdings", holdings)):
        with (args.out / f"{name}.jsonl").open("w", encoding="utf-8") as out:
            out.writelines(row.model_dump_json() + "\n" for row in rows)
    links = sum(len(h.links) for h in holdings)
    print(f"{len(nodes)} rulings, {len(holdings)} holdings, {links} links → {args.out}")


if __name__ == "__main__":
    main()
