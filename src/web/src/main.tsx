import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router";
import "./app.css";
import { ErrorBoundary } from "./components/shell/ErrorBoundary";
import { Shell } from "./components/shell/Shell";
import { DataProvider } from "./lib/data";
import { I18nProvider } from "./lib/i18n";
import { Briefing } from "./pages/Briefing";
import { LawWatch } from "./pages/LawWatch";
import { LegalRules } from "./pages/LegalRules";
import { Precedents } from "./pages/Precedents";
import { Rules } from "./pages/Rules";
import { Trends } from "./pages/Trends";

// The pipeline data changes once a week: no refetch when the window gets focus.
const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 5 * 60 * 1000, refetchOnWindowFocus: false, retry: 1 } },
});

const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root element");

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <I18nProvider>
        <ErrorBoundary>
          <Suspense fallback={<div className="grid h-full place-items-center text-muted">…</div>}>
            <DataProvider>
              <BrowserRouter>
                <Shell>
                  <Routes>
                    <Route path="/" element={<Briefing />} />
                    <Route path="/regeln" element={<Rules />} />
                    <Route path="/praxis" element={<Precedents />} />
                    <Route path="/rechtssaetze" element={<LegalRules />} />
                    <Route path="/gesetzgebung" element={<LawWatch />} />
                    <Route path="/trends" element={<Trends />} />
                  </Routes>
                </Shell>
              </BrowserRouter>
            </DataProvider>
          </Suspense>
        </ErrorBoundary>
      </I18nProvider>
    </QueryClientProvider>
  </StrictMode>,
);
