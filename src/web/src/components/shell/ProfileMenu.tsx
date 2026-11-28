// The profile of the demo user: the guided tour and the reset of all decisions.

import { ChevronsUpDown } from "lucide-react";
import { useResetDecisions, useUndoEvent } from "../../api/decisions";
import { errorKey } from "../../lib/errors";
import { useI18n } from "../../lib/i18n";
import { Menu } from "../ui/Menu";
import { MenuItem } from "../ui/MenuItem";
import { startTour } from "./coverSeen";
import { useToast } from "./toastContext";

export function ProfileMenu() {
  const { t } = useI18n();
  const toast = useToast();
  const reset = useResetDecisions({ onError: (error) => toast(t(errorKey(error))) });
  const undo = useUndoEvent({ onError: (error) => toast(t(errorKey(error))) });
  return (
    <Menu
      label={t("profile.label")}
      size="md"
      triggerClassName="flex items-center gap-1 rounded-full"
      trigger={
        <>
          <span className="grid size-8 place-items-center rounded-full bg-topaz text-[12.5px] font-bold text-on-topaz-badge">RD</span>
          <ChevronsUpDown size={13} className="text-on-ink/60" />
        </>
      }
    >
      <div className="px-2.5 pb-2 pt-1.5">
        <div className="font-semibold text-ink">Rechtsdienst</div>
        <div className="text-[12.5px] text-muted">Suva · Demo</div>
      </div>
      <MenuItem onClick={startTour}>{t("tour.start")}</MenuItem>
      <MenuItem
        onClick={() => {
          // The hook shows an error; the undo then has no event.
          const done = reset.mutateAsync().catch(() => undefined);
          toast(t("toast.reset"), {
            label: t("toast.undo"),
            run: () => void done.then((eventId) => eventId !== undefined && undo.mutate(eventId)),
          });
        }}
      >
        {t("profile.reset")}
      </MenuItem>
    </Menu>
  );
}
