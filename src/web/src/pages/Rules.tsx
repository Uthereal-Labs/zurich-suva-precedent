// The relevance rules: how the score arises, what a change of the weights moves, and the corrections of the lawyer.

import { RotateCcw, Save } from "lucide-react";
import { useRules } from "../api/queries";
import { useResetRules, useSaveRules } from "../api/rules";
import { Corrections } from "../components/rules/Corrections";
import { Effect } from "../components/rules/Effect";
import { Weights } from "../components/rules/Weights";
import { useToast } from "../components/shell/toastContext";
import { Button } from "../components/ui/Button";
import { useData } from "../lib/data";
import { errorKey } from "../lib/errors";
import { LOCALE, useI18n } from "../lib/i18n";
import { useKeyedState } from "../lib/keyedState";
import { effectOf, sameSettings, withCutoff, withReview, type FeatureId, type Settings } from "../lib/rules";

export function Rules() {
  const { t, n, lang } = useI18n();
  const { rows } = useData();
  const { data: rules } = useRules();
  const toast = useToast();
  const onError = (error: Error) => toast(t(errorKey(error)));
  const save = useSaveRules({ onError });
  const reset = useResetRules({ onError });
  const ids = rules.features.map((feature) => feature.name);
  const defaults: Settings = {
    weights: Object.fromEntries(rules.features.map((feature) => [feature.name, feature.points])) as Settings["weights"],
    cutoff: rules.cut_off,
    review: rules.review_from,
    cap: rules.feature_cap,
  };
  // The sliders start again from the rules of the API when they change (a save, a reset).
  const [settings, setSettings] = useKeyedState<Settings>(JSON.stringify(defaults), defaults);
  const changed = !sameSettings(settings, defaults, ids);
  const effect = effectOf(rows, settings);
  const percent = (share: number) => `${n(Math.round(share * 100))} %`;

  return (
    <div className="enter h-full overflow-auto">
      <div className="mx-auto max-w-[1180px] px-7 py-6">
        <h1 className="h-page">{t("rules.title")}</h1>
        <p className="mt-1.5 max-w-[70ch] text-muted">{t("rules.lead")}</p>

        <div className="mt-8 grid grid-cols-[minmax(0,62fr)_minmax(0,38fr)] gap-12">
          <div className="flex min-w-0 flex-col gap-10">
            <Weights
              ids={ids}
              rules={rules}
              settings={settings}
              setWeight={(id: FeatureId, value: number) => setSettings({ ...settings, weights: { ...settings.weights, [id]: value } })}
              setCutoff={(value) => setSettings(withCutoff(settings, value))}
              setReview={(value) => setSettings(withReview(settings, value))}
            />
            <Effect before={effect.before} after={effect.after} moves={effect.moves} />

            <div className="flex gap-2.5">
              <Button
                variant="primary"
                disabled={!changed || save.isPending}
                onClick={() =>
                  save.mutate(
                    { features: settings.weights, cut_off: settings.cutoff, review_from: settings.review },
                    { onSuccess: () => toast(t("rules.saved")) },
                  )
                }
              >
                <Save size={16} strokeWidth={1.6} />
                {t("rules.save")}
              </Button>
              <Button onClick={() => setSettings(defaults)} disabled={!changed}>
                <RotateCcw size={16} strokeWidth={1.6} />
                {t("rules.reset")}
              </Button>
              {rules.saved && (
                <Button disabled={changed || reset.isPending} onClick={() => reset.mutate(undefined, { onSuccess: () => toast(t("rules.defaultsBack")) })}>
                  {t("rules.defaults")}
                </Button>
              )}
            </div>

            <section className="flex flex-col gap-6">
              {rules.measures.length > 0 && (
                <div className="max-w-[70ch] text-[13px] text-muted">
                  {rules.measures.map((measure) => (
                    <p key={measure.quarter} className="num">
                      {t("rules.measured", {
                        q: measure.quarter,
                        found: n(measure.found),
                        relevant: n(measure.relevant),
                        selected: n(measure.selected),
                        r: percent(measure.recall),
                        p: percent(measure.precision),
                        f: measure.f2.toFixed(2),
                      })}
                    </p>
                  ))}
                  <p className="mt-1">{t("rules.measuredNote")}</p>
                </div>
              )}
              <div>
                <h2 className="h-sec">{t("rules.exclusions")}</h2>
                <p className="mt-1.5 max-w-[70ch] text-text">
                  {t("rules.exclusionsD", {
                    q: new Intl.ListFormat(LOCALE[lang]).format(rules.exclusions.quarters),
                    r: n(rules.exclusions.relevant),
                    n: n(rules.exclusions.excluded),
                  })}
                </p>
              </div>
            </section>
          </div>

          <aside className="flex min-w-0 flex-col gap-10">
            <Corrections rows={rows} />
          </aside>
        </div>
      </div>
    </div>
  );
}
