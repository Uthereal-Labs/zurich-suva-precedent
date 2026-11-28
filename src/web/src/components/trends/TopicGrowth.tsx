// The growing topics: the rulings on the merits of each quarter as a sparkline, and the change of the last quarter.

import type { Trends } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { growth } from "../../lib/trends";

const WIDTH = 96;
const HEIGHT = 26;

function Sparkline({ counts }: { counts: number[] }) {
  const most = Math.max(1, ...counts);
  const points = counts.map((count, index) => [(index / Math.max(1, counts.length - 1)) * WIDTH, HEIGHT - (count / most) * (HEIGHT - 3) - 1.5]);
  const last = points.at(-1) ?? [WIDTH, HEIGHT];
  return (
    <svg width={WIDTH} height={HEIGHT} aria-hidden className="overflow-visible">
      <polyline points={points.map((point) => point.join(",")).join(" ")} fill="none" stroke="var(--color-ink)" strokeWidth={1.6} strokeLinejoin="round" />
      <circle cx={last[0]} cy={last[1]} r={2.6} fill="var(--color-orange)" />
    </svg>
  );
}

export function TopicGrowth({ topics }: { topics: Trends["topics"] }) {
  const { t } = useI18n();
  return (
    <ul className="grid gap-x-10 sm:grid-cols-2">
      {growth(topics).map((topic) => (
        <li key={topic.topic} className="flex items-center gap-4 border-b border-line py-2.5">
          <span className="min-w-0 flex-1 truncate text-ink">{t(`topic.${topic.topic}`)}</span>
          <Sparkline counts={topic.counts} />
          <span className="num w-[52px] text-right text-[12.5px] text-muted">{topic.counts.join(" · ")}</span>
          <span className={`num w-[64px] text-right font-semibold ${topic.change > 10 ? "text-orange-ink" : topic.change < -10 ? "text-muted" : "text-ink"}`}>
            {topic.change > 0 ? "↑" : topic.change < 0 ? "↓" : "→"} {Math.abs(topic.change)}%
          </span>
        </li>
      ))}
    </ul>
  );
}
