import { useEffect, useState } from "react";
import { AskPage } from "./components/AskPage";
import { EvaluationPage } from "./components/EvaluationPage";
import { HealthPage } from "./components/HealthPage";
import { SummaryPage } from "./components/SummaryPage";
import { getHealth } from "./lib/api";
import type { Health } from "./lib/types";

const PAGES = {
  "#/": "Ask",
  "#/summary": "Summarise",
  "#/evaluation": "Results",
  "#/health": "Health",
} as const;
type Page = keyof typeof PAGES;
const current = (): Page => (location.hash in PAGES ? (location.hash as Page) : "#/");

export function App() {
  const [page, setPage] = useState<Page>(current);
  const [health, setHealth] = useState<Health | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    const onHash = () => setPage(current());
    addEventListener("hashchange", onHash);
    return () => removeEventListener("hashchange", onHash);
  }, []);

  const refreshHealth = () =>
    getHealth().then(
      (h) => {
        setHealth(h);
        setOffline(false);
      },
      () => setOffline(true),
    );
  useEffect(() => void refreshHealth(), []);

  return (
    <>
      <header className="top">
        <a className="brand" href="#/">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 2h10l4 4v16H5z" />
            <path d="M8 10h8M8 17h5" />
            <path d="M8 13.5h8" />
          </svg>
          Contract Intelligence
        </a>
        <nav aria-label="Pages">
          {(Object.keys(PAGES) as Page[]).map((hash) => (
            <a key={hash} href={hash} aria-current={page === hash ? "page" : undefined}>
              {PAGES[hash]}
            </a>
          ))}
        </nav>
      </header>
      <Notice health={health} offline={offline} />
      {/* Kept mounted, so what is running survives a look at another page. */}
      <div hidden={page !== "#/"}>
        <AskPage
          ready={health?.status === "ok"}
          budget={health?.budget}
          onSpent={refreshHealth}
        />
      </div>
      <div hidden={page !== "#/summary"}>
        <SummaryPage ready={health?.status === "ok"} onSpent={refreshHealth} />
      </div>
      {page === "#/evaluation" && <EvaluationPage />}
      {page === "#/health" && <HealthPage />}
    </>
  );
}

function Notice({ health, offline }: { health: Health | null; offline: boolean }) {
  let message = "";
  if (offline) message = "I can't reach the server. Start it, then reload this page.";
  else if (health?.status === "degraded")
    message = `The server started without its data: ${health.error ?? "unknown reason"}`;
  else if (health && !health.api_key_set)
    message = "No API key is set. You can browse contracts, but questions need OPENAI_API_KEY in .env.";
  return message ? (
    <p className="notice" role="status">
      {message}
    </p>
  ) : null;
}
