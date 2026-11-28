// A slider for a weight or a threshold, in points. The value is rounded to whole points.

import { points } from "../../lib/data";
import { round } from "../../lib/rules";
import { Slider } from "../ui/Slider";

interface WeightSliderProps {
  value: number;
  onChange: (value: number) => void;
  label: string;
  unit: string;
  min?: number;
}

export function WeightSlider({ value, onChange, label, unit, min = 0 }: WeightSliderProps) {
  return <Slider value={value} min={min} onChange={(next) => onChange(round(next))} label={label} valueText={(next) => `${points(next)} ${unit}`} />;
}
