// Catches an error in the routed page, so the rail and the top strip stay usable. An API error shows the text of its code.

import { Component, type ReactNode } from "react";
import { errorKey } from "../../lib/errors";
import { useI18n } from "../../lib/i18n";
import { Button } from "../ui/Button";

function Fallback({ error }: { error: unknown }) {
  const { t } = useI18n();
  return (
    <div className="grid h-full place-items-center">
      <div className="flex flex-col items-center gap-4">
        <p className="text-ink">{t(errorKey(error))}</p>
        <Button onClick={() => window.location.reload()}>{t("error.reload")}</Button>
      </div>
    </div>
  );
}

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean; error: unknown }> {
  state = { failed: false, error: null as unknown };

  static getDerivedStateFromError(error: unknown) {
    return { failed: true, error };
  }

  render() {
    return this.state.failed ? <Fallback error={this.state.error} /> : this.props.children;
  }
}
