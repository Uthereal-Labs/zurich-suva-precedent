"""MCP server for the term base: the tools a harness (FX) or the app uses to find the legal wording in each language.

DETAILS >>>
The server is a thin layer over TermBase (suva.terminology.base); every tool is one TermBase method, so the harness,
the writer and the app read the same terminology. It runs over stdio for FX (`.mcp.json`) and can run over
streamable HTTP for the app. SUVA_TERMS_HOUSE selects the house-term file (the experiments use the Q3+Q4 file, so
the held-out summaries do not leak).

Usage: python -m suva.terminology.server [--http]
"""

import sys
from functools import cache
from typing import Annotated, Literal

from mcp.server import MCPServer
from pydantic import Field

from suva.terminology.base import LawHit, RulingUsage, TermBase, TermSheet
from suva.terminology.mine import HouseTerm

server = MCPServer(
    "suva-terminology",
    instructions="Swiss social insurance terminology in German and French: Suva's house terms, the official law "
    "text (UVG, UVV, ATSG, ATSV, IVG, IVV, BGG, BV) and the wording of the Federal Supreme Court in its rulings.",
)


Phrase = Annotated[str, Field(description="A word or phrase to find, in the given language.")]
Language = Annotated[Literal["de", "fr"], Field(description="The language of the phrase: de or fr.")]


@cache
def base() -> TermBase:
    return TermBase.from_env()


@server.tool()
def search_house_terms(
    query: Annotated[str, Field(description="A German or French word or phrase.")],
) -> list[HouseTerm]:
    """Suva's own German/French term pairs (from its summaries) whose German or French side contains the query.

    The count says how often Suva used the pair. Prefer these terms: they are how Suva's lawyers write.
    """
    return base().search_house_terms(query)


@server.tool()
def search_law(phrase: Phrase, language: Language) -> list[LawHit]:
    """Paragraphs of the official Swiss law text (Fedlex) in `language` that contain the phrase.

    Each hit has the citation and the same paragraph in the other language, which gives the official counterpart.
    """
    return base().search_law(phrase, language)


@server.tool()
def search_rulings(phrase: Phrase, language: Language) -> RulingUsage:
    """How many social insurance rulings of the Federal Supreme Court in `language` use the exact phrase, with examples.

    Zero means the court does not use this wording; try a shorter or more usual form.
    """
    return base().search_rulings(phrase, language)


@server.tool()
def term_sheet(
    norms: Annotated[list[str], Field(description='The cited provisions, for example "Art. 6 UVG".')],
    concepts: Annotated[list[str], Field(description="The German words of the legal concepts.")],
) -> TermSheet:
    """The terminology for one ruling: the cited provisions in German and French and the terms of its concepts."""
    return base().sheet(norms, concepts)


if __name__ == "__main__":
    if "--http" in sys.argv:
        server.run("streamable-http")
    else:
        server.run("stdio")
