// One column for each working day, on the decision or the publication date. A square above the axis is one accepted
// ruling: grade 4 full orange, grade 3 an orange edge. The bar below is the volume that was rejected that day: its
// bright upper part is grade 2 (worth a look), its faint lower part grade 1. Click a day, a week or a month, or drag
// across days, to set the period. Click a square to open its ruling. Each day is a button laid over its column, so
// the keyboard reaches it; the focus ring is drawn in the chart.

import { motion, useReducedMotion } from "motion/react";
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from "react";
import { useNavigate } from "react-router";
import { useData, type Range, type Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { buildDays, changedCases, ordered, squareAt, sumDays, type Day } from "../../lib/timeline";
import { EASE, useEase } from "../ui/Motion";
import { TimelineLabels } from "./TimelineLabels";
import { TimelineTip, useFigures } from "./TimelineTip";

const HEIGHT = 124;
const AXIS = 78;
const LABELS = HEIGHT - 16;
const GAP = 1.5;
/** The intro is one wave from left to right: each column rises, overshoots a little and settles. */
const WAVE_SPREAD = 0.7;
const WAVE_STEP = 0.6;
const WAVE_RISE = 7;
const WAVE_OVERSHOOT = -2.5;
/** The intro plays once per app load, and again when the cover lands on the strip. */
let introPlayed = false;
const POP = { scale: [1, 1.3, 1] };
const POP_STYLE = { transformBox: "fill-box", transformOrigin: "center" } as const;

export function Timeline({ selected, wave = false }: { selected: string | null; wave?: boolean }) {
  const { rows, range, setRange } = useData();
  const { date, t } = useI18n();
  const figures = useFigures();
  const navigate = useNavigate();
  const box = useRef<HTMLFieldSetElement>(null);
  const [width, setWidth] = useState(600);
  const [hover, setHover] = useState<Day | null>(null);
  const [ruling, setRuling] = useState<Row | null>(null);
  const [drag, setDrag] = useState<Range | null>(null);
  /** The one day column in the tab order (roving focus); the others are reached with the arrow keys. */
  const [stop, setStop] = useState(0);
  const [focused, setFocused] = useState(false);
  const columns = useRef<(HTMLButtonElement | null)[]>([]);
  const ease = useEase();
  const reduce = useReducedMotion();
  const [intro] = useState(() => (wave || !introPlayed) && !reduce);
  useEffect(() => {
    introPlayed = true;
  }, []);

  // Rulings whose grade the lawyer just changed: their square pops once.
  const [shown, setShown] = useState({ rows, changed: new Set<string>() });
  let changed = shown.changed;
  if (shown.rows !== rows) {
    changed = changedCases(shown.rows, rows);
    setShown({ rows, changed });
  }
  const popTransition = reduce ? { duration: 0 } : { duration: 0.26, ease: EASE };
  const pop = (row: Row) => (changed.has(row.case) ? { animate: POP, transition: popTransition, style: POP_STYLE } : {});

  useLayoutEffect(() => {
    const element = box.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setWidth(element.clientWidth));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const { days, span, months, weeks } = buildDays(rows);
  const step = width / Math.max(span, 1);
  const tallest = Math.max(...days.map((day) => day.kept.length), 1);
  const size = Math.max(3, Math.min(10, step - 2, (AXIS - 6) / tallest - GAP));
  const most = Math.max(...days.map((day) => day.look.length + day.rejected), 1);
  const below = LABELS - AXIS - 4;
  const marked = drag ?? range;
  const active = (iso: string) => !marked || (iso >= marked.from && iso <= marked.to);
  const toggle = (next: Range) => {
    setHover(null);
    setRange(range?.from === next.from && range.to === next.to ? null : next);
  };
  const open = (row: Row) => {
    // The list must hold the ruling that opens: a period that leaves it out is cleared.
    if (range && !(row.decided >= range.from && row.decided <= range.to)) setRange(null);
    navigate(`/?f=relevant&u=${encodeURIComponent(row.case)}`);
  };

  /** The day column and the ruling square under the pointer. */
  const pointAt = (event: PointerEvent<HTMLFieldSetElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    let day: Day | undefined;
    for (const each of days) if (each.position * step <= x) day = each;
    const square = day && y < AXIS ? squareAt(day, AXIS - 3 - y, size, GAP) : null;
    return { day, square, y };
  };

  const onDayKey = (event: KeyboardEvent<HTMLButtonElement>, column: number) => {
    const next = event.key === "ArrowRight" ? column + 1 : event.key === "ArrowLeft" ? column - 1 : -1;
    if (next < 0 || next >= days.length) return;
    event.preventDefault();
    setStop(next);
    setHover(days[next]);
    columns.current[next]?.focus();
  };

  const band = marked && days.filter((day) => day.iso >= marked.from && day.iso <= marked.to);
  const dragging = drag && drag.from !== drag.to ? drag : null;
  // The tooltip stands beside its day, on the side with more room, so it stays inside the strip without a measure.
  const anchor = ruling ? days.find((day) => day.iso === ruling.decided) : dragging ? days.find((day) => day.iso === dragging.to) : hover;


  const tipAt = (day: Day): CSSProperties =>
    day.position * step < width / 2 ? { left: (day.position + 1) * step + 8 } : { right: width - day.position * step + 8 };

  // Grade 4 is a full orange square, grade 3 an orange edge (as StatusSquare).
  const square = (row: Row, x: number, y: number) => (
    <g key={`${row.case}-${row.effective}`}>
      <motion.rect
        x={row.effective === 4 ? x : x + 0.6}
        y={row.effective === 4 ? y : y + 0.6}
        width={row.effective === 4 ? size : size - 1.2}
        height={row.effective === 4 ? size : size - 1.2}
        fill={row.effective === 4 ? "var(--color-orange)" : "none"}
        filter="url(#glow)"
        stroke={row.effective === 4 ? undefined : "var(--color-orange)"}
        strokeWidth={row.effective === 4 ? undefined : 1.2}
        {...pop(row)}
      />
      {(row.case === selected || row.case === ruling?.case) && (
        <rect x={x - 2.5} y={y - 2.5} width={size + 5} height={size + 5} fill="none" stroke="var(--color-on-ink)" strokeWidth={1.4} />
      )}
    </g>
  );

  return (
    <fieldset
      ref={box}
      aria-label={t("cov.days")}
      className={`relative h-[124px] min-w-0 touch-none select-none ${ruling ? "cursor-pointer" : ""}`}
      onPointerDown={(event) => {
        const { day, y } = pointAt(event);
        if (!day || event.button !== 0 || y >= LABELS) return;
        event.currentTarget.setPointerCapture(event.pointerId);
        setDrag({ from: day.iso, to: day.iso });
      }}
      onPointerMove={(event) => {
        const { day, square: under, y } = pointAt(event);
        if (drag && day && day.iso !== drag.to) setDrag({ ...drag, to: day.iso });
        setRuling(drag ? null : under);
        setHover(day && y < LABELS ? day : null);
      }}
      onPointerUp={(event) => {
        if (!drag) return;
        const { square: under } = pointAt(event);
        if (drag.from !== drag.to) setRange(ordered(drag.from, drag.to));
        else if (under) open(under);
        else toggle({ from: drag.from, to: drag.from });
        setDrag(null);
      }}
      onPointerCancel={() => setDrag(null)}
      onPointerLeave={() => {
        setHover(null);
        setRuling(null);
      }}
    >
      <svg width={width} height={HEIGHT} aria-hidden className="block">
        <defs>
          <filter id="glow" x="-100%" y="-100%" width="300%" height="300%">
            <feGaussianBlur stdDeviation="1.6" result="blur" />
            <feFlood floodColor="var(--color-orange)" floodOpacity="0.6" />
            <feComposite in2="blur" operator="in" />
            <feMerge>
              <feMergeNode />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        {band && band.length > 0 && (
          <rect
            x={band[0].position * step}
            y={0}
            width={(band[band.length - 1].position + 1 - band[0].position) * step}
            height={LABELS}
            fill="var(--color-on-ink)"
            opacity={0.14}
          />
        )}
        {weeks.map(
          (week) =>
            week.position > 0 && (
              <line
                key={week.iso}
                x1={week.position * step - step * 0.22}
                x2={week.position * step - step * 0.22}
                y1={AXIS + 2}
                y2={LABELS}
                stroke="var(--color-on-ink)"
                strokeOpacity={0.16}
                strokeDasharray="2 3"
              />
            ),
        )}
        {months.map((month) => {
          const x = Math.max(0, month.position * step - 1);
          return <line key={month.iso} x1={x} x2={x} y1={4} y2={LABELS} stroke="var(--color-on-ink)" strokeOpacity={0.22} />;
        })}
        {days.map((day, column) => {
          const x = day.position * step + (step - size) / 2;
          const dim = !active(day.iso) ? 0.28 : !drag && hover && hover.iso !== day.iso ? 0.55 : 1;
          // The squares of the accepted rulings stack up from the axis.
          const top = (at: number) => AXIS - 3 - (at + 1) * size - at * GAP;
          const delay = (column / days.length) * WAVE_SPREAD;
          return (
            <motion.g
              key={day.iso}
              initial={intro ? { opacity: 0, y: WAVE_RISE } : false}
              animate={intro ? { opacity: 1, y: [WAVE_RISE, WAVE_OVERSHOOT, 0] } : { opacity: 1, y: 0 }}
              transition={{ ...ease(WAVE_STEP, delay), y: { duration: WAVE_STEP, delay, ease: "easeOut", times: [0, 0.62, 1] } }}
            >
              <g style={{ opacity: dim, transition: `opacity ${hover ? 100 : 150}ms var(--ease-out-soft)` }}>
                <rect
                  x={day.position * step}
                  y={0}
                  width={step}
                  height={LABELS}
                  fill="transparent"
                  stroke={focused && column === stop ? "var(--color-on-ink)" : "none"}
                  strokeWidth={2}
                />
                {day.kept.map((row, at) => square(row, x, top(at)))}
                {day.look.length > 0 && (
                  <rect x={x} y={AXIS + 2} width={size} height={(day.look.length / most) * below} fill="var(--color-on-ink)" fillOpacity={0.85} />
                )}
                {day.rejected > 0 && (
                  <rect
                    x={x}
                    y={AXIS + 2 + (day.look.length / most) * below}
                    width={size}
                    height={(day.rejected / most) * below}
                    fill="var(--color-on-ink)"
                    fillOpacity={0.3}
                  />
                )}
              </g>
            </motion.g>
          );
        })}
        <line x1={0} x2={width} y1={AXIS} y2={AXIS} stroke="var(--color-on-ink)" strokeOpacity={0.5} />
      </svg>
      {days.map((day, column) => (
        <button
          key={day.iso}
          ref={(element) => {
            columns.current[column] = element;
          }}
          type="button"
          tabIndex={column === stop ? 0 : -1}
          aria-pressed={range?.from === day.iso && range.to === day.iso}
          aria-label={`${date(day.iso, true)}: ${figures({ kept: day.kept.length, look: day.look.length, rejected: day.rejected })}`}
          style={{ left: day.position * step, width: step, height: LABELS }}
          className="absolute top-0 cursor-[inherit] outline-none"
          onFocus={(event) => {
            setStop(column);
            // Keyboard focus only: a click on a column shows no ring and no tooltip.
            if (!event.currentTarget.matches(":focus-visible")) return;
            setFocused(true);
            setHover(day);
          }}
          onBlur={() => {
            setFocused(false);
            setHover(null);
          }}
          onKeyDown={(event) => onDayKey(event, column)}
          // The pointer sets the period on pointer up; this handles Enter and Space only (no pointer detail).
          onClick={(event) => event.detail === 0 && toggle({ from: day.iso, to: day.iso })}
        />
      ))}
      <TimelineLabels months={months} weeks={weeks} step={step} range={range} onToggle={toggle} />
      {anchor && (
        <div aria-hidden className="tip pointer-events-none absolute top-1 z-50 w-max max-w-[360px] border border-on-ink/15 shadow-float" style={tipAt(anchor)}>
          <TimelineTip
            ruling={ruling}
            period={dragging && { ...ordered(dragging.from, dragging.to), ...sumDays(days, ordered(dragging.from, dragging.to)) }}
            day={hover}
          />
        </div>
      )}
    </fieldset>
  );
}
