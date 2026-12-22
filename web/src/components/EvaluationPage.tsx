import { useEffect, useState } from "react";
import { getEvaluation } from "../lib/api";
import type { Comparison, Evaluation, Grades } from "../lib/types";
import { Icon, type IconName } from "./Icon";

const percent = (value: number | null) => (value === null ? "n/a" : `${Math.round(value * 100)}%`);

export function EvaluationPage() {
  const [data, setData] = useState<Evaluation | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    getEvaluation().then(setData, (e: Error) => setError(e.message));
  }, []);

  if (error) return <main className="results"><p className="problem" role="alert">{error}</p></main>;
  if (!data) return <main className="results" aria-busy="true"><p>Loading results…</p></main>;
  const { baseline, agent } = data;
  return (
    <main className="results">
      <header>
        <h1>How good are the answers?</h1>
        <p>
          The same development questions were answered in two ways: with a first answer only, and
          with a second check that looks further when needed. They were written against the contract
          PDFs, and a separate model graded each answer against the reference.
        </p>
      </header>
      {baseline && (
        <div className="card grades">
          <GradeBar label="First answer only" grades={baseline.grades} />
          {agent && <GradeBar label="With checking and research" grades={agent.grades_agent} />}
        </div>
      )}
      {agent ? <AgentResult result={agent} /> : <NotRun />}
      {baseline && (
        <section className="card">
          <h2>The first answer on its own</h2>
          <dl>
            <Fact name="When it declines to answer, it is right to" value={percent(baseline.abstention.precision)} />
            <Fact
              name={`Declines questions the contract does not answer (${baseline.abstention.absent})`}
              value={percent(baseline.abstention.recall)}
            />
            <Fact name="Average time" value={`${(baseline.latency_ms_mean / 1000).toFixed(1)} s`} />
            <Fact
              name="Average cost per question"
              value={`$${(baseline.cost_usd / baseline.questions).toFixed(4)}`}
            />
          </dl>
        </section>
      )}
    </main>
  );
}

function NotRun() {
  return (
    <section className="card">
      <h2>The agent has not been scored yet</h2>
      <p>
        Run <code>uv run python scripts/agent_eval.py</code> to compare it with the first answer on
        the same questions. It needs an API key and stops at the spending limit.
      </p>
    </section>
  );
}

function AgentResult({ result: r }: { result: Comparison }) {
  // With no losses the bootstrap interval cannot go below zero, so the exact test decides.
  const clear = r.mcnemar_p < 0.05;
  return (
    <section className="card">
      <h2>
        {r.wins} newly correct, {r.losses} no longer correct
      </h2>
      <p>
        {clear
          ? "That is more than chance alone would explain."
          : "The difference is small enough that it could be chance."}{" "}
        Exact McNemar p = {r.mcnemar_p.toFixed(3)}. This is one run, so treat it as preliminary.
        {!r.complete && " The run is incomplete: it covers only the questions finished so far."}
      </p>
      <dl>
        <Fact name="Questions" value={String(r.questions)} />
        <Fact name="Needed a closer look" value={String(r.escalated)} />
        <Fact name="Declines when the contract has no answer" value={percent(r.abstention_agent.recall)} />
        <Fact name="Added cost" value={`$${r.cost_usd.toFixed(2)}`} />
      </dl>
      {r.changed.length > 0 && (
        <table>
          <caption>Questions whose grade changed</caption>
          <thead>
            <tr>
              <th scope="col">Question</th>
              <th scope="col">Before</th>
              <th scope="col">After</th>
            </tr>
          </thead>
          <tbody>
            {r.changed.map((c) => (
              <tr key={c.question_id}>
                <td>{c.question_id}</td>
                <td>{c.before.replaceAll("_", " ")}</td>
                <td>{c.after.replaceAll("_", " ")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

function GradeBar({ label, grades }: { label: string; grades: Grades }) {
  const parts: { name: string; icon: IconName; text: string; n: number }[] = [
    { name: "correct", icon: "check", text: "correct", n: grades.correct },
    { name: "partial", icon: "half", text: "partly correct", n: grades.partially_correct },
    { name: "incorrect", icon: "cross", text: "incorrect", n: grades.incorrect },
  ];
  const total = parts.reduce((sum, { n }) => sum + n, 0);
  return (
    <figure>
      <figcaption>
        {label}
        <strong>
          {grades.correct} of {total} correct
        </strong>
      </figcaption>
      <div className="grade-bar" aria-hidden="true">
        {parts.map(
          ({ name, n }) => n > 0 && <span key={name} className={name} style={{ flexGrow: n }} />,
        )}
      </div>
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
    </figure>
  );
}

function Fact({ name, value }: { name: string; value: string }) {
  return (
    <div>
      <dt>{name}</dt>
      <dd>{value}</dd>
    </div>
  );
}
