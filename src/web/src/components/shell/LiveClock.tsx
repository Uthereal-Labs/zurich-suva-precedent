// A live clock for the cover page and the top of the rail: the flag and city of the viewer, the date and the time to the second.
// The place comes from the time zone of the device, so the app asks for no location permission.

import { useEffect, useState } from "react";
import { LOCALE, useI18n } from "../../lib/i18n";
import { FlipCard } from "./FlipCard";

/** Time zone to country, for the zones a Suva user is likely in. Other zones fall back to the browser language. */
const ZONES: Record<string, string> = {
  "Europe/Zurich": "CH",
  "Europe/Busingen": "CH",
  "Europe/Berlin": "DE",
  "Europe/Paris": "FR",
  "Europe/Vienna": "AT",
  "Europe/Rome": "IT",
  "Europe/Vaduz": "LI",
  "Europe/London": "GB",
  "Europe/Amsterdam": "NL",
  "Europe/Brussels": "BE",
  "Europe/Madrid": "ES",
  "America/New_York": "US",
};

/** A country code as its flag: each letter becomes a regional indicator symbol. */
function flag(country: string): string {
  return [...country.toUpperCase()].map((letter) => String.fromCodePoint(0x1f1e6 + letter.charCodeAt(0) - 65)).join("");
}

function place(): { flag: string; city: string } {
  const zone = Intl.DateTimeFormat().resolvedOptions().timeZone ?? "";
  const country = ZONES[zone] ?? navigator.language.split("-")[1] ?? "";
  const city = zone.includes("/") ? (zone.split("/").at(-1) ?? "").replaceAll("_", " ").replace("Zurich", "Zürich") : "";
  return { flag: /^[A-Z]{2}$/i.test(country) ? flag(country) : "", city };
}

/** `tile`: the two cards at the bottom of the band: the flag and the short date ("Sat 28 Nov"), then the split-flap
 * time. `short`: the height of the folded strip's tiles. */
export function LiveClock({ tile = false, short = false }: { tile?: boolean; short?: boolean }) {
  const { lang } = useI18n();
  const [now, setNow] = useState(() => new Date());
  const [where] = useState(place);

  useEffect(() => {
    // Tick on the full second, so the seconds change together with the system clock.
    const timer = { id: 0 };
    const schedule = () => {
      timer.id = window.setTimeout(() => {
        setNow(new Date());
        schedule();
      }, 1000 - (Date.now() % 1000));
    };
    schedule();
    return () => window.clearTimeout(timer.id);
  }, []);

  const day = now.toLocaleDateString(
    LOCALE[lang],
    tile ? { weekday: "short", day: "numeric", month: "short" } : { weekday: "short", day: "numeric", month: "long", year: "numeric" },
  );
  const time = now.toLocaleTimeString(LOCALE[lang], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

  if (tile) {
    // Two cards of light frosted glass: the flag and the date, then the time on white flip cards. The time card has
    // the height of a grade tile, so both rows end on one line.
    const [hours, minutes, seconds] = time.split(":");
    const colon = (
      <span aria-hidden className="clock-colon text-[15px] font-semibold leading-none text-on-ink/80">
        :
      </span>
    );
    return (
      <div className="flex flex-col gap-2" role="timer" aria-live="off">
        <div className="flex items-center justify-center gap-1.5 bg-on-ink/15 py-1.5 text-[12px] font-medium leading-none text-on-ink backdrop-blur-md">
          {where.flag && (
            <span className="text-[13px] leading-none" aria-hidden>
              {where.flag}
            </span>
          )}
          {day}
        </div>
        <time
          className={`flex items-center justify-center gap-1 bg-on-ink/15 backdrop-blur-md ${short ? "h-[38px] rounded-[19px]" : "h-[44.64px]"}`}
          dateTime={now.toISOString()}
          aria-label={time}
        >
          <FlipCard value={hours} short={short} />
          {colon}
          <FlipCard value={minutes} short={short} />
          {colon}
          <FlipCard value={seconds} short={short} />
        </time>
      </div>
    );
  }

  return (
    <span className="flex items-center gap-2 whitespace-nowrap text-[12.5px] text-on-ink/80" role="timer" aria-live="off">
      {where.flag && (
        <span className="text-[15px] leading-none" aria-hidden>
          {where.flag}
        </span>
      )}
      {where.city && <span className="font-medium text-on-ink">{where.city}</span>}
      <span aria-hidden>·</span>
      <span>{day}</span>
      <span aria-hidden>·</span>
      <time className="num font-medium text-on-ink" dateTime={now.toISOString()}>
        {time}
      </time>
    </span>
  );
}
