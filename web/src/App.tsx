import { useEffect, useState } from "react";
import { AskPage } from "./components/AskPage";
import { EvaluationPage } from "./components/EvaluationPage";
import { getHealth } from "./lib/api";
import type { Health } from "./lib/types";

const PAGES = { "#/": "Ask", "#/evaluation": "Results" } as const;
type Page = keyof typeof PAGES;
const current = (): Page => (location.hash === "#/evaluation" ? "#/evaluation" : "#/");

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
      <header className="bar">
        <a className="brand" href="#/">
          Contract <mark>Intelligence</mark>
        </a>
        <nav aria-label="Pages">
          {(Object.keys(PAGES) as Page[]).map((hash) => (
            <a key={hash} href={hash} aria-current={page === hash ? "page" : undefined}>
              {PAGES[hash]}
            </a>
          ))}
        </nav>
        {health?.budget && (
          <p className="budget">
            ${health.budget.spent_usd.toFixed(2)} of ${health.budget.limit_usd.toFixed(2)} spent
          </p>
        )}
      </header>
      <Notice health={health} offline={offline} />
      {/* Kept mounted, so a running question survives a look at the results. */}
      <div hidden={page !== "#/"}>
        <AskPage ready={health?.status === "ok"} onSpent={refreshHealth} />
      </div>
      {page === "#/evaluation" && <EvaluationPage />}
    </>
  );
}

function Notice({ health, offline }: { health: Health | null; offline: boolean }) {
  let message = "";
  if (offline) message = "The server is not reachable. Start it, then reload this page.";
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
