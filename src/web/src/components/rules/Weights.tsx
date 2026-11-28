// The features with their weights, and the two thresholds of the grade.

import type { Rules } from "../../api/types";
import { points } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { featureFigures } from "../../lib/relevance";
import { MIN_CUTOFF, type FeatureId, type Settings } from "../../lib/rules";
import { WeightSlider } from "./WeightSlider";

interface WeightsProps {
  ids: FeatureId[];
  rules: Rules;
  settings: Settings;
  setWeight: (id: FeatureId, value: number) => void;
  setCutoff: (value: number) => void;
  setReview: (value: number) => void;
}

// The two ends of a slider, above its column: what a move to the left and to the right does.
function Ends({ left, right }: { left: string; right: string }) {
  return (
    <div aria-hidden className="grid grid-cols-[minmax(0,1fr)_200px_48px] gap-5 text-[11.5px] text-muted">
      <span />
      <span className="flex justify-between">
        <span>{left}</span>
        <span>{right}</span>
      </span>
      <span />
    </div>
  );
}

export function Weights({ ids, rules, settings, setWeight, setCutoff, setReview }: WeightsProps) {
  const { t } = useI18n();
  const unit = t("rules.points");
  const threshold = (label: string, value: number, onChange: (value: number) => void, min = 0) => (
    <div className="grid grid-cols-[minmax(0,1fr)_200px_48px] items-center gap-5 py-3">
      <span className="font-medium text-ink">{label}</span>
      <WeightSlider value={value} onChange={onChange} label={label} unit={unit} min={min} />
      <span className="num text-right font-semibold text-ink">{points(value)}</span>
    </div>
  );
  return (
    <section>
      <h2 className="h-sec">{t("rules.features")}</h2>
      <div className="mt-1">
        <Ends left={t("rules.endLess")} right={t("rules.endMore")} />
      </div>
      <div className="mt-2 border-t border-line">
        {ids.map((id) => (
          <div key={id} className="grid grid-cols-[minmax(0,1fr)_200px_48px] items-center gap-5 border-b border-line py-3">
            <div className="min-w-0">
              <div className="font-medium text-ink">{t(`feat.${id}`)}</div>
              <div className="mt-0.5 text-[12.5px] text-muted">{t(`featwhy.${id}`, featureFigures(id, rules))}</div>
            </div>
            <WeightSlider value={settings.weights[id]} onChange={(value) => setWeight(id, value)} label={t(`feat.${id}`)} unit={unit} />
            <span className="num text-right font-semibold text-ink">{points(settings.weights[id])}</span>
          </div>
        ))}
      </div>
      <div className="mt-3">
        <Ends left={t("rules.endWider")} right={t("rules.endStricter")} />
        {threshold(t("rules.cutoff"), settings.cutoff, setCutoff, MIN_CUTOFF)}
        {threshold(t("rules.review"), settings.review, setReview)}
      </div>
    </section>
  );
}
