import { getReleaseCheck } from "../lib/api";
import type { ReleaseCheck as Release, ReleaseCheckItem } from "../lib/types";
import { useRequest } from "../lib/useRequest";
import { plural, seconds } from "../lib/words";
import { Icon, type IconName } from "./Icon";
import { LoadFailed } from "./LoadFailed";

type Look = { text: string; icon: IconName; swatch: string };

const VERDICT: Record<Release["verdict"], Look> = {
  ship: { text: "Ready to ship", icon: "check", swatch: "correct" },
  dont_ship: { text: "Not ready to ship", icon: "cross", swatch: "incorrect" },
  not_enough_data: { text: "Not enough data to say", icon: "question", swatch: "declined" },
};
const STATUS: Record<ReleaseCheckItem["status"], Look> = {
  pass: { text: "Passed", icon: "check", swatch: "correct" },
  fail: { text: "Did not pass", icon: "cross", swatch: "incorrect" },
  not_measured: { text: "Not measured", icon: "question", swatch: "declined" },
};
/** The same words as in the live numbers above. */
const PLAIN_LABEL: Record<string, string> = { p95_time: "19 in 20 answers arrive within" };

/** Whether a new version may replace the old one, judged from two saved test runs. */
export function ReleaseCheck() {
  const { data, error, loading, retry } = useRequest("/release-check", getReleaseCheck);
  return (
    <section className="card" aria-labelledby="release-check" aria-busy={loading}>
      <h2 id="release-check">Is the new version ready?</h2>
      {error ? (
        <LoadFailed message={error} onRetry={retry} />
      ) : data ? (
        <Result release={data} />
      ) : (
        <p>Loading…</p>
      )}
    </section>
  );
}

function Result({ release: { baseline, candidate, questions, verdict, checks } }: { release: Release }) {
  const { text, icon, swatch } = VERDICT[verdict];
  return (
    <>
      <div className="verdict" data-verdict={verdict}>
        <span className={`swatch ${swatch}`}>
          <Icon name={icon} />
        </span>
        <p className="big-number">{text}</p>
        <p>{explain(verdict, checks)}</p>
      </div>
      <p className="hint">
        Compares the new version, {candidate}, with the baseline, {baseline}, on the same{" "}
        {plural(questions, "question")}. These are saved test runs, not live questions.
      </p>
      <ul className="checks">
        {checks.map((check) => (
          <Check key={check.name} check={check} />
        ))}
      </ul>
    </>
  );
}

function explain(verdict: Release["verdict"], checks: ReleaseCheckItem[]): string {
  const failed = checks.filter((c) => c.status === "fail").length;
  const missing = checks.filter((c) => c.status === "not_measured").length;
  const were = missing === 1 ? "was" : "were";
  if (verdict === "ship") return "Every check passed.";
  if (verdict === "not_enough_data")
    return `Nothing failed, but ${plural(missing, "check")} ${were} not measured, so this is not a pass.`;
  const rest = missing ? `, and ${missing} ${were} not measured` : "";
  return `${plural(failed, "check")} did not pass${rest}.`;
}

function Check({ check }: { check: ReleaseCheckItem }) {
  const { text, icon, swatch } = STATUS[check.status];
  return (
    <li>
      <div className="check-top">
        <h3>{PLAIN_LABEL[check.name] ?? check.label}</h3>
        <span className="check-status">
          <span className={`swatch ${swatch}`}>
            <Icon name={icon} />
          </span>
          {text}
        </span>
      </div>
      <p>{check.reason}</p>
      <dl>
        <div>
          <dt>Baseline</dt>
          <dd>{amount(check.baseline, check.unit)}</dd>
        </div>
        <div>
          <dt>New version</dt>
          <dd>{amount(check.candidate, check.unit)}</dd>
        </div>
        <div>
          <dt>Limit</dt>
          <dd>{check.limit}</dd>
        </div>
      </dl>
    </li>
  );
}

function amount(value: number | null, unit: ReleaseCheckItem["unit"]): string {
  if (value === null) return "No value";
  if (unit === "usd") return `$${value.toFixed(4)}`;
  return unit === "ms" ? seconds(value) : String(value);
}
