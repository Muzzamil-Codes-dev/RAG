import { useState } from "react";
import { getUsage } from "../lib/api";
import type { Usage } from "../lib/types";
import { useRequest } from "../lib/useRequest";
import { dollars, plural, seconds } from "../lib/words";
import { DayChart } from "./DayChart";
import { Fact } from "./Fact";
import { Icon, type IconName } from "./Icon";

const PERIODS = [7, 30, 90];
const P95_NEEDS = 20; // Below this the server sends no p95.

export function HealthPage() {
  return (
    <main className="results">
      <header>
        <h1>How is the app doing?</h1>
        <p>What happened to the questions people asked. The questions themselves are not kept here.</p>
      </header>
      <LiveUse />
    </main>
  );
}

function LiveUse() {
  const [days, setDays] = useState(7);
  const { data, error, loading, retry } = useRequest(`/usage?days=${days}`, getUsage);
  return (
    <section className="card grades" aria-labelledby="live-use" aria-busy={loading}>
      <div className="card-top">
        <h2 id="live-use">Questions asked</h2>
        <fieldset className="scopes">
          <legend className="sr-only">Period</legend>
          {PERIODS.map((n) => (
            <label key={n}>
              <input type="radio" name="period" checked={days === n} onChange={() => setDays(n)} />
              <span>{n} days</span>
            </label>
          ))}
        </fieldset>
      </div>
      {error ? (
        <LoadFailed message={error} onRetry={retry} />
      ) : !data ? (
        <p>Loading…</p>
      ) : data.total === 0 ? (
        <div className="nothing-yet">
          <Icon name="question" />
          <h3>No questions in the last {data.days} days</h3>
          <p>Once someone asks one, you will see how it went, how long it took and what it cost.</p>
          <a className="soft-button" href="#/">
            Ask a question
          </a>
        </div>
      ) : (
        <Numbers usage={data} />
      )}
    </section>
  );
}

function Numbers({ usage }: { usage: Usage }) {
  const { outcomes, latency_ms: time, cost_usd: cost } = usage;
  const parts: { name: string; icon: IconName; text: string; n: number }[] = [
    { name: "correct", icon: "check", text: "answered", n: outcomes.answered },
    { name: "partial", icon: "half", text: "partly answered", n: outcomes.partially_answered },
    { name: "declined", icon: "search", text: "with no answer found", n: outcomes.declined },
    { name: "incorrect", icon: "cross", text: "failed", n: outcomes.failed },
  ];
  return (
    <>
      <div>
        <p className="big-number">{plural(usage.total, "question")}</p>
        <p className="hint">in the last {usage.days} days</p>
        <ul>
          {parts.map(({ name, icon, text, n }) => (
            <li key={name}>
              <span className={`swatch ${name}`}>
                <Icon name={icon} />
              </span>
              {n} {text}
            </li>
          ))}
        </ul>
      </div>
      <DayChart days={usage.by_day} />
      <dl>
        <Fact
          name="Usual time to answer"
          value={time.median === null ? "Not timed yet" : seconds(time.median)}
          note="Answers reused from earlier are left out of the times."
        />
        <Fact
          name="19 in 20 answers arrive within"
          value={time.p95 === null ? "Not enough yet" : seconds(time.p95)}
          note={
            time.p95 === null
              ? `Needs ${P95_NEEDS} timed questions. There ${time.measured === 1 ? "is" : "are"} ${time.measured} so far.`
              : undefined
          }
        />
        <Fact name="Answers reused from earlier" value={String(usage.saved)} />
        {/* Without a cost for every 1,000, no cost is known, and then a total of 0 means nothing. */}
        <Fact name="Spent in total" value={cost.per_1000 === null ? "Not known" : dollars(cost.total)} />
        <Fact
          name="Cost for every 1,000 questions"
          value={cost.per_1000 === null ? "Not known" : dollars(cost.per_1000)}
        />
      </dl>
    </>
  );
}

function LoadFailed({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <div className="failed" role="alert">
      <p>This could not be loaded</p>
      <p>{message}</p>
      <button type="button" className="soft-button" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}
