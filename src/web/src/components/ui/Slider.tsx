// A slider for one value. Its thumb reads the value with its unit to a screen reader.

import { Slider as Base } from "@base-ui/react/slider";

interface SliderProps {
  value: number;
  onChange: (value: number) => void;
  label: string;
  /** The text that a screen reader says for a value. */
  valueText: (value: number) => string;
  min?: number;
  max?: number;
  step?: number;
}

export function Slider({ value, onChange, label, valueText, min = 0, max = 1, step = 0.05 }: SliderProps) {
  return (
    <Base.Root value={value} min={min} max={max} step={step} onValueChange={(next) => onChange(next as number)} className="w-full">
      <Base.Control className="flex h-6 w-full touch-none items-center">
        <Base.Track className="relative h-[3px] w-full rounded-full bg-line">
          <Base.Indicator className="rounded-full bg-topaz" />
          <Base.Thumb
            aria-label={label}
            getAriaValueText={(_formatted, next) => valueText(next)}
            className="size-4 rounded-full border-2 border-topaz bg-surface outline-none focus-visible:ring-4 focus-visible:ring-topaz-soft"
          />
        </Base.Track>
      </Base.Control>
    </Base.Root>
  );
}
