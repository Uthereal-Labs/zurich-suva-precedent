// How often the court denies a medical report its value as evidence, per quarter, and of which kind the reports are.

import type { Trends } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { Tip } from "../ui/Tip";

export function MedicalEvidence({ trends }: { trends: Trends }) {
  const { t, n } = useI18n();
  const medical = trends.medical;
  const rejected = medical.rejected.reduce((a, b) => a + b, 0);
  const discussed = medical.discussed.reduce((a, b) => a + b, 0);
  const most = Math.max(1, ...medical.kinds.map((kind) => kind.count));
  return (
    <div className="grid gap-x-12 gap-y-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
      <div>
        <p className="flex items-baseline gap-3">
          <span className="num text-[40px] font-semibold leading-none tracking-[-0.03em] text-ink">{discussed ? Math.round((rejected / discussed) * 100) : 0}%</span>
          <span className="text-muted">{t("trends.medicalRate", { r: n(rejected), d: n(discussed) })}</span>
        </p>
        <div className="mt-4 flex h-24 items-end gap-3">
          {trends.quarters.map((quarter, index) => {
            const share = medical.discussed[index] ? medical.rejected[index] / medical.discussed[index] : 0;
            return (
              <Tip key={quarter} text={t("trends.medicalTip", { q: quarter, r: n(medical.rejected[index]), d: n(medical.discussed[index]) })}>
                <span className="flex h-full flex-1 cursor-default flex-col justify-end">
                  <span className="num mb-1 text-center text-[12px] font-medium text-ink">{Math.round(share * 100)}%</span>
                  <span className="block min-h-[2px] bg-ink/80" style={{ height: `${share * 100 * 2}%` }} />
                  <span className="num mt-1 text-center text-[11px] text-muted">{quarter}</span>
                </span>
              </Tip>
            );
          })}
        </div>
      </div>
      <div>
        <h3 className="h-sec mb-2">{t("trends.medicalKinds")}</h3>
        <ul className="border-t border-line text-[13px]">
          {medical.kinds.map(({ kind, count }) => (
            <li key={kind} className="grid grid-cols-[minmax(0,180px)_minmax(0,1fr)_40px] items-center gap-3 border-b border-line py-2">
              <span className="text-ink">{t(`report.${kind}`)}</span>
              <span className="h-[12px]">
                <span className="block h-full bg-ink/80" style={{ width: `${(count / most) * 100}%` }} />
              </span>
              <span className="num text-right font-medium text-ink">{n(count)}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
