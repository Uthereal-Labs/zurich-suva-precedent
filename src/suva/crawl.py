"""Crawl Federal Supreme Court rulings from entscheidsuche.ch.

DETAILS >>>
bger.ch blocks scripts with a bot wall, so the source is entscheidsuche.ch, the open mirror of Swiss
court decisions. Its search API lists the rulings with their metadata; each ruling has one HTML file.
The crawl can resume: it writes each file atomically and skips the files that exist.

Usage: python -m suva.crawl data/rulings [--start 2025-07-01] [--end 2026-06-30] [--workers 8]
"""

import argparse
import json
import time
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Final

SEARCH_URL: Final = "https://entscheidsuche.ch/_search.php"
DOCS_URL: Final = "https://entscheidsuche.ch/docs/"
USER_AGENT: Final = "KnowledgeObjects-HackApertus/0.1 (+https://github.com/Uthereal-Labs/zurich-suva-precedent)"
PAGE_SIZE: Final = 1000
RETRIES: Final = 5
SOURCE_FIELDS: Final = [
    "id",
    "date",
    "reference",
    "language",
    "hierarchy",
    "title",
    "meta",
    "scrapedate",
    "abstract",
    "attachment.content_url",
]


def http_request(url: str, body: dict | None = None, accept: str | None = None) -> bytes:
    """GET (or POST a JSON body) with retries and exponential backoff on network errors, 429 and 5xx."""
    data = json.dumps(body).encode() if body is not None else None
    headers = {"User-Agent": USER_AGENT} | ({"Content-Type": "application/json"} if data else {})
    headers |= {"Accept": accept} if accept else {}
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if (error.code != 429 and error.code < 500) or attempt == RETRIES - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == RETRIES - 1:
                raise
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def list_rulings(start: str, end: str, hierarchies: Sequence[str] = ("CH_BGer",)) -> Iterator[dict]:
    """Yield the search metadata of every decision in the hierarchies (default: all Federal Supreme Court rulings)
    decided from start to end (inclusive). CH_BGer_008 is chamber 8; CH_BGE_007 is part V of the leading cases."""
    query = {
        "bool": {
            "filter": [{"terms": {"hierarchy": list(hierarchies)}}, {"range": {"date": {"gte": start, "lte": end}}}]
        }
    }
    after: list | None = None
    while True:
        body = {"size": PAGE_SIZE, "_source": SOURCE_FIELDS, "sort": [{"date": "asc"}, {"id": "asc"}], "query": query}
        if after:
            body["search_after"] = after
        hits = json.loads(http_request(SEARCH_URL, body))["hits"]["hits"]
        yield from (hit["_source"] for hit in hits)
        if len(hits) < PAGE_SIZE:
            return
        after = hits[-1]["sort"]


def download_rulings(rulings: list[dict], html_dir: Path, workers: int) -> tuple[int, list[str]]:
    """Download the missing HTML files. Return the number of downloads and the IDs that failed."""
    html_dir.mkdir(parents=True, exist_ok=True)
    missing = [r for r in rulings if not (html_dir / f"{r['id']}.html").exists()]

    def fetch(ruling: dict) -> None:
        target = html_dir / f"{ruling['id']}.html"
        partial = target.with_suffix(".part")
        partial.write_bytes(http_request(ruling["attachment"]["content_url"]))
        partial.replace(target)

    failed = []
    with ThreadPoolExecutor(workers) as pool:
        futures = {pool.submit(fetch, ruling): ruling["id"] for ruling in missing}
        for done, future in enumerate(as_completed(futures), 1):
            if future.exception():
                failed.append(futures[future])
            if done % 500 == 0:
                print(f"downloaded {done}/{len(missing)}", flush=True)
    return len(missing) - len(failed), failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("out", type=Path)
    parser.add_argument("--start", default="2025-07-01")
    parser.add_argument("--end", default="2026-06-30")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--hierarchy", nargs="*", default=["CH_BGer"])
    args = parser.parse_args()

    started = time.monotonic()
    rulings = list(list_rulings(args.start, args.end, args.hierarchy))
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "index.jsonl").open("w", encoding="utf-8") as index:
        index.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rulings)
    print(f"listed {len(rulings)} rulings in {time.monotonic() - started:.0f}s", flush=True)

    downloaded, failed = download_rulings(rulings, args.out / "html", args.workers)
    print(f"downloaded {downloaded}, failed {len(failed)} in {time.monotonic() - started:.0f}s")
    if failed:
        raise SystemExit(f"failed: {failed[:20]} (run again to retry)")


if __name__ == "__main__":
    main()
