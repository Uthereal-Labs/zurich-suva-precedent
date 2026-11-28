"""MCP server for triage: Suva's earlier decisions and the considerations of any ruling.

DETAILS >>>
A thin layer over CaseBase (suva.triage.cases). Every decision tool takes `before` (the decision date of the ruling
under review), so only the decisions of earlier quarters are visible.

Usage: python -m suva.triage.server [--http]
"""

import sys
from functools import cache
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from suva.graph.server import Before, Concept, Norm, Wording
from suva.triage.cases import CaseBase, Consideration, Decision

server = MCPServer(
    "suva-cases",
    instructions="Suva's decisions on earlier Federal Supreme Court rulings (kept for its lawyers or left out), "
    "with what each ruling held and Suva's summary, and the considerations of any ruling.",
)


@cache
def base() -> CaseBase:
    return CaseBase.from_env()


@server.tool()
def similar_decisions(text: Wording, before: Before) -> list[Decision]:
    """Suva's decisions on the eight earlier rulings closest to a text (a legal question or rule), best first."""
    return base().similar_decisions(text, before)


@server.tool()
def decisions_on(before: Before, norm: Norm = "", concept: Concept = "") -> list[Decision]:
    """Suva's decisions on earlier rulings with a principal rule on a provision (same article) and/or a concept."""
    return base().decisions_on(norm, concept, before)


@server.tool()
def consideration(
    case: Annotated[str, Field(description='A case number, for example "8C_123/2024".')],
    reference: Annotated[str, Field(description='A consideration, for example "E. 4.2".')],
) -> Consideration:
    """The text of one consideration of a ruling ("E. 4.2", with its sub-considerations)."""
    return base().consideration(case, reference)


if __name__ == "__main__":
    if "--http" in sys.argv:
        server.run("streamable-http")
    else:
        server.run("stdio")
