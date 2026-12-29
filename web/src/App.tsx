import { useEffect, useState } from "react";
import { AccountMenu } from "./components/AccountMenu";
import { AskPage } from "./components/AskPage";
import { Brand } from "./components/Brand";
import { EvaluationPage } from "./components/EvaluationPage";
import { HealthPage } from "./components/HealthPage";
import { LoadFailed } from "./components/LoadFailed";
import { SignIn } from "./components/SignIn";
import { SummaryPage } from "./components/SummaryPage";
import { getHealth, SIGNED_OUT } from "./lib/api";
import { getMe, type Me } from "./lib/auth";
import type { Health } from "./lib/types";

const PAGES = {
  "#/": "Ask",
  "#/summary": "Summarise",
  "#/evaluation": "Results",
  "#/health": "Health",
} as const;
type Page = keyof typeof PAGES;
const current = (): Page => (location.hash in PAGES ? (location.hash as Page) : "#/");

type Visitor = { state: "looking" } | { state: "down"; message: string } | { state: "known"; me: Me | null };

/** Someone who is not signed in sees only the sign-in page. The server checks this again. */
export function App() {
  const [visitor, setVisitor] = useState<Visitor>({ state: "looking" });
  const know = (me: Me | null) => setVisitor({ state: "known", me });
  const look = () =>
    void getMe().then(know, (e: Error) => setVisitor({ state: "down", message: e.message }));

  useEffect(look, []);
  useEffect(() => {
    const onSignedOut = () => know(null);
    addEventListener(SIGNED_OUT, onSignedOut);
    return () => removeEventListener(SIGNED_OUT, onSignedOut);
  }, []);

  if (visitor.state === "looking") return null;
  if (visitor.state === "down")
    return (
      <main className="notice">
        <LoadFailed message={visitor.message} onRetry={look} />
      </main>
    );
  if (!visitor.me) return <SignIn onSignedIn={know} />;
  return <Workspace key={visitor.me.email} me={visitor.me} onSignedOut={() => know(null)} />;
}

function Workspace({ me, onSignedOut }: { me: Me; onSignedOut: () => void }) {
  const pages = (Object.keys(PAGES) as Page[]).filter((p) => p !== "#/health" || me.role === "admin");
  const [wanted, setPage] = useState<Page>(current);
  const page = pages.includes(wanted) ? wanted : "#/";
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
        <Brand />
        <div className="top-end">
          <nav aria-label="Pages">
            {pages.map((hash) => (
              <a key={hash} href={hash} aria-current={page === hash ? "page" : undefined}>
                {PAGES[hash]}
              </a>
            ))}
          </nav>
          <AccountMenu me={me} onSignedOut={onSignedOut} />
        </div>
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
    message = `The server started without its data. ${health.error ?? "Tell whoever runs this app."}`;
  else if (health && !health.api_key_set)
    message = "You can browse the contracts, but questions are switched off: this server has no API key.";
  return message ? (
    <p className="notice" role="status">
      {message}
    </p>
  ) : null;
}
