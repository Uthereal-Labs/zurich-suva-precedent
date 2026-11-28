// A field for whole minutes, from 0 to 600, for the hours meter.

import { MAX_MINUTES, minutesOf } from "../../lib/trends";
import { Field } from "../ui/Field";

export function MinutesField({ id, label, text, onText }: { id: string; label: string; text: string; onText: (text: string) => void }) {
  const value = minutesOf(text);
  return (
    <label className="flex flex-col gap-1.5 text-[13px]" htmlFor={id}>
      {label}
      <Field
        id={id}
        type="number"
        inputMode="numeric"
        min={0}
        max={MAX_MINUTES}
        step={1}
        aria-valuemin={0}
        aria-valuemax={MAX_MINUTES}
        aria-valuenow={value}
        className="num w-[120px]"
        value={text}
        onChange={(event) => onText(event.target.value.replace(/[^0-9]/g, ""))}
        onBlur={() => onText(text === "" ? "" : String(value))}
      />
    </label>
  );
}
