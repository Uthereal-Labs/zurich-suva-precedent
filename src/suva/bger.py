"""Read bger.ch with a local browser: the daily lists of new rulings, and the rulings missing from the crawl.

DETAILS >>>
bger.ch protects its pages with a bot wall (Incapsula). This module drives a local Chrome with Playwright:
a person solves the challenge in the window once, then the tabs load the daily lists. Load slowly: at 3 tabs
without pauses, Imperva blocked the IP ("Access denied, Error 15"). The default is 1 tab with a random pause
of 0.5 to 1.5 seconds between pages (about 1 page per second), and the run stops at once on a block.
The cookies stay in a persistent profile under the output folder. When a tab meets the wall again, it waits
until the person solves it. Each list is saved raw (one file for each publication date), so the parser can
change without a new download. Dates that are saved already are skipped.

`lists` saves the daily lists. `rulings` downloads the rulings in `missing.json` (see suva.publications) into
the crawl folder, with their metadata in `bger-index.jsonl` in the same shape as the search metadata.

Usage: python -m suva.bger lists data/bger [--start 2025-07-01] [--end today] [--tabs 1] [--pause 1.0]
       python -m suva.bger rulings data/bger --crawl data/rulings
"""

import argparse
import asyncio
import json
import random
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Final

from playwright.async_api import BrowserContext, Page, async_playwright
from playwright.async_api import Error as PlaywrightError

LIST_URL: Final = (
    "https://www.bger.ch/ext/eurospider/live/de/php/aza/http/index_aza.php?date={day:%Y%m%d}&lang=de&mode=news"
)
# Only the challenge page has this iframe. Normal pages also load an Incapsula script, so do not test for that.
WALL_MARKER: Final = 'id="main-iframe"'
WALL_TIMEOUT_S: Final = 600
RETRIES: Final = 5
BLOCK_MARKERS: Final = ("Access denied", "This request was blocked")


class BlockedError(RuntimeError):
    """Imperva blocked the IP. Retries make the block longer, so the run stops."""


async def _pass_wall(page: Page) -> None:
    """Wait until the page is not the bot wall. A person solves the challenge in the browser window."""
    if WALL_MARKER not in await page.content():
        return
    for frame in page.frames:
        content = await frame.content()
        if any(marker in content for marker in BLOCK_MARKERS):
            raise BlockedError(f"blocked by Imperva at {page.url}: wait before the next run")
    print(f"Bot wall in a tab: solve the challenge in the Chrome window ({page.url})", flush=True)
    for _ in range(WALL_TIMEOUT_S):
        await asyncio.sleep(1)
        if WALL_MARKER not in await page.content():
            return
    raise TimeoutError("the bot wall was not solved in time")


async def _load_list(page: Page, day: date) -> str:
    """Load the list of one publication day. Retry until the page shows the list header for that day."""
    header = f"Liste der am&nbsp;<b>{day:%d.%m.%Y}"
    for attempt in range(RETRIES):
        try:
            # Wait for the full load: the list is a server-rendered table, complete at the "load" event.
            await page.goto(LIST_URL.format(day=day), wait_until="load")
            await _pass_wall(page)
            if header in (content := await page.content()):
                return content
        except PlaywrightError as error:
            print(f"{day}: {error.message.splitlines()[0]} (attempt {attempt + 1})", flush=True)
        await asyncio.sleep(2**attempt)
    raise RuntimeError(f"{day}: no valid list after {RETRIES} attempts")


async def _save_list(page: Page, day: date, out: Path, failed: list[date]) -> None:
    try:
        (out / f"{day:%Y-%m-%d}.html").write_text(await _load_list(page, day), encoding="utf-8")
        print(f"saved {day}", flush=True)
    except RuntimeError as error:
        print(error, flush=True)
        failed.append(day)


async def save_daily_lists(out: Path, start: date, end: date, tabs: int, pause: float) -> list[date]:
    """Save the missing weekday lists from start to end. Return the days without a valid list."""
    lists = out / "lists"
    lists.mkdir(parents=True, exist_ok=True)
    # The court publishes no lists on weekends.
    days = [
        day
        for day in (start + timedelta(offset) for offset in range((end - start).days + 1))
        if day.weekday() < 5 and not (lists / f"{day:%Y-%m-%d}.html").exists()
    ]
    print(f"{len(days)} daily lists to load", flush=True)
    failed: list[date] = []
    if not days:
        return failed

    async with async_playwright() as playwright:
        context: BrowserContext = await playwright.chromium.launch_persistent_context(
            out / "chrome-profile", channel="chrome", headless=False
        )
        first = context.pages[0] if context.pages else await context.new_page()
        # One tab passes the bot wall before the other tabs start.
        await _save_list(first, days[0], lists, failed)
        pages = [first, *[await context.new_page() for _ in range(tabs - 1)]]
        queue = iter(days[1:])

        async def work(page: Page) -> None:
            for day in queue:
                await asyncio.sleep(random.uniform(pause / 2, pause * 3 / 2))
                await _save_list(page, day, lists, failed)

        await asyncio.gather(*(work(page) for page in pages))
        await context.close()
    return sorted(failed)


def _search_meta(publication: dict, page: str) -> dict:
    """Metadata in the shape of the entscheidsuche.ch search hits, so suva.rulings reads both sources alike."""
    case, decided = publication["case"], publication["decided"]
    number = re.match(r"\d+", case)
    chamber = f"CH_BGer_{int(number[0]) if number else 0:03d}"
    heading = re.search(r"(Urteil vom|Arrêt du|Sentenza del)", page)
    language = {"Urteil vom": "de", "Arrêt du": "fr", "Sentenza del": "it"}[heading[0]] if heading else "de"
    return {
        "id": f"{chamber}_{case.replace('_', '-').replace('/', '-')}_{decided}",
        "date": decided,
        "reference": [case],
        "language": language,
        "hierarchy": ["CH", "CH_BGer", chamber],
        "title": {"de": f"Bundesgericht {date.fromisoformat(decided):%d.%m.%Y} {case}"},
        "scrapedate": f"{date.today()}",
        "attachment": {"content_url": publication["url"]},
    }


async def save_missing_rulings(bger: Path, crawl: Path, pause: float) -> None:
    """Download the rulings that are in the bger.ch lists but not in the crawl."""
    missing = json.loads((bger / "missing.json").read_text(encoding="utf-8"))
    (crawl / "html").mkdir(parents=True, exist_ok=True)
    metas = []
    async with async_playwright() as playwright:
        context = await playwright.chromium.launch_persistent_context(
            bger / "chrome-profile", channel="chrome", headless=False
        )
        page = context.pages[0] if context.pages else await context.new_page()
        for publication in missing:
            await asyncio.sleep(random.uniform(pause / 2, pause * 3 / 2))
            await page.goto(publication["url"], wait_until="load")
            await _pass_wall(page)
            content = await page.content()
            if publication["case"] not in content or 'class="para"' not in content:
                raise RuntimeError(f"{publication['case']}: the page is not the ruling")
            meta = _search_meta(publication, content)
            (crawl / "html" / f"{meta['id']}.html").write_text(content, encoding="utf-8")
            metas.append(meta)
            print(f"saved {publication['case']}", flush=True)
        await context.close()
    with (crawl / "bger-index.jsonl").open("w", encoding="utf-8") as index:
        index.writelines(json.dumps(meta, ensure_ascii=False) + "\n" for meta in metas)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("mode", choices=["lists", "rulings"])
    parser.add_argument("out", type=Path)
    parser.add_argument("--crawl", type=Path, default=Path("data/rulings"))
    parser.add_argument("--start", type=date.fromisoformat, default=date(2025, 7, 1))
    # Publication can follow the decision by months: read the lists up to today to catch every Q2 2026 ruling.
    parser.add_argument("--end", type=date.fromisoformat, default=date.today())
    parser.add_argument("--tabs", type=int, default=1)
    parser.add_argument("--pause", type=float, default=1.0, help="mean pause between pages in seconds")
    args = parser.parse_args()
    if args.mode == "rulings":
        asyncio.run(save_missing_rulings(args.out, args.crawl, args.pause))
    elif failed := asyncio.run(save_daily_lists(args.out, args.start, args.end, args.tabs, args.pause)):
        raise SystemExit(f"no valid list for {len(failed)} days: {failed} (run again to retry)")


if __name__ == "__main__":
    main()
