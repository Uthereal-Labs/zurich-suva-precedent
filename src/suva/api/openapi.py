"""Write the OpenAPI spec of the API to a file, without a running server.

Usage: python -m suva.api.openapi src/web/openapi.json   (make openapi also generates the TypeScript types)
"""

import argparse
import json
from pathlib import Path

from suva.api.app import create_app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.write_text(json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
