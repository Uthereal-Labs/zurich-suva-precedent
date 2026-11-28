"""MCP server for the case-law graph: the tools a harness (FX) or the app uses to read the history of case law.

DETAILS >>>
The server is a thin layer over GraphBase (suva.graph.base); every tool is one GraphBase method. Every tool takes
`before` (ISO date): pass the decision date of the ruling under review, so that only earlier case law is visible.
SUVA_GRAPH_DIR selects the data folder.

Usage: python -m suva.graph.server [--http]
"""

import sys
from functools import cache
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from suva.graph.base import GraphBase, HoldingView, Line, Precedent

server = MCPServer(
    "suva-graph",
    instructions="History of Swiss social insurance case law since 2020: Federal Supreme Court rulings of the "
    "social law chambers, all leading cases (BGE part V) with their headnotes, and the principal holdings of each "
    "ruling with the precedents it confirms, specifies or departs from.",
)


# Every tool parameter has a description: models call tools better with one, and some endpoints require it.
Before = Annotated[str, Field(description="ISO date of the ruling under review: only earlier items are visible.")]
Norm = Annotated[str, Field(description='A provision, for example "Art. 6 Abs. 2 UVG". Empty for any provision.')]
Concept = Annotated[str, Field(description="A German word for a legal concept. Empty for any concept.")]
Target = Annotated[str, Field(description='A precedent: "BGE 141 V 9" or a case number "8C_123/2024".')]
Wording = Annotated[str, Field(description="The German or French wording of a legal question or rule.")]


@cache
def base() -> GraphBase:
    return GraphBase.from_env()


@server.tool()
def line(before: Before, norm: Norm = "", concept: Concept = "") -> Line:
    """The case law on a provision ("Art. 6 Abs. 2 UVG": all of Art. 6 UVG) and/or a concept (German word, matched in
    the text), before a date, oldest first: leading cases with headnote (change = change of case law) and holdings."""
    return base().line(norm, concept, before)


@server.tool()
def cited_by(target: Target, before: Before) -> list[HoldingView]:
    """The holdings that cite a precedent ("BGE 141 V 9" or "8C_123/2024"), each with its relation in `links`."""
    return base().cited_by(target, before)


@server.tool()
def precedent(target: Target, before: Before) -> Precedent:
    """A precedent ("BGE 141 V 9" or "8C_123/2024"): its headnote, its ruling and the holdings of that ruling."""
    return base().precedent(target, before)


@server.tool()
def search_holdings(text: Wording, before: Before) -> list[HoldingView]:
    """The ten holdings closest to a text (German or French wording of a rule), before a date."""
    return base().search_holdings(text, before)


if __name__ == "__main__":
    if "--http" in sys.argv:
        server.run("streamable-http")
    else:
        server.run("stdio")
