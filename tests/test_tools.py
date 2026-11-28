import asyncio
import importlib

import pytest

SERVERS = ["suva.assistant.server", "suva.graph.server", "suva.terminology.server", "suva.triage.server"]


@pytest.mark.parametrize("module", SERVERS)
def test_every_tool_and_parameter_has_a_description(module: str) -> None:
    tools = asyncio.run(importlib.import_module(module).server.list_tools())
    missing = [
        f"{tool.name}.{name}"
        for tool in tools
        for name, schema in tool.input_schema.get("properties", {}).items()
        if not schema.get("description")
    ]
    missing += [tool.name for tool in tools if not tool.description]
    assert not missing
