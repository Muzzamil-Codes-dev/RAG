import { useEffect, useState } from "react";
import { getEvaluation } from "../lib/api";
import type { Comparison, Evaluation, Grades } from "../lib/types";

const percent = (value: number | null) => (value === null ? "n/a" : `${Math.round(value * 100)}%`);

export function EvaluationPage() {
  const [data, setData] = useState<Evaluation | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    getEvaluation().then(setData, (e: Error) => setError(e.message));
  }, []);

  if (error) return <main className="results"><p className="failure" role="alert">{error}</p></main>;
  if (!data) return <main className="results" aria-busy="true"><p>Loading results…</p></main>;
  const { baseline, agent } = data;
  return (
    <main className="results">
      <h1>Does the agent help?</h1>
      <p className="lead">
        Both versions answer the same development questions, written against the contract PDFs. A
        separate model grades each answer against the reference.
      </p>
      {baseline && (
        <div className="bars">
          <GradeBar label="First answer only" grades={baseline.grades} />
          {agent && <GradeBar label="With verifier and agent" grades={agent.grades_agent} />}
          <ul className="legend">
            <li className="correct">Correct</li>
            <li className="partial">Partly correct</li>
            <li className="incorrect">Incorrect</li>
          </ul>
        </div>
      )}
      {agent ? <AgentResult result={agent} /> : <NotRun />}
      {baseline && (
        <section>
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
    <section>
      <h2>The agent has not been scored yet</h2>
      <p>
        Run <code>uv run python scripts/agent_eval.py</code> to compare it with the first answer on
        the same questions. It needs an API key and stops at the spending limit.
      </p>
    </section>
  );
}

function AgentResult({ result: r }: { result: Comparison }) {
  const clear = r.ci95[0] > 0 || r.ci95[1] < 0;
  return (
    <section>
      <h2>
        {r.wins} newly correct, {r.losses} no longer correct
      </h2>
      <p>
        {clear
          ? "The difference is larger than chance alone would explain."
          : "The difference is small enough that it could be chance."}{" "}
        Exact McNemar p = {r.mcnemar_p.toFixed(3)}. This is one run, so treat it as preliminary.
        {!r.complete && " The run is incomplete: it covers only the questions finished so far."}
      </p>
      <dl>
        <Fact name="Questions" value={String(r.questions)} />
        <Fact name="Handed to the agent" value={String(r.escalated)} />
        <Fact name="Declines when it should" value={percent(r.abstention_agent.recall)} />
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
  const parts = [
    ["correct", grades.correct],
    ["partial", grades.partially_correct],
    ["incorrect", grades.incorrect],
  ] as const;
  const total = parts.reduce((sum, [, n]) => sum + n, 0);
  return (
    <figure>
      <figcaption>
        {label}
        <strong>
          {grades.correct} of {total} correct
        </strong>
      </figcaption>
      <div className="bar-track" role="img" aria-label={`${grades.correct} correct, ${grades.partially_correct} partly correct, ${grades.incorrect} incorrect`}>
        {parts.map(
          ([name, n]) =>
            n > 0 && (
              <span key={name} className={name} style={{ flexGrow: n }}>
                {n}
              </span>
            ),
        )}
      </div>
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
