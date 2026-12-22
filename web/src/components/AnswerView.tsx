import { clauseLabel, contractOf } from "../lib/api";
import type { Answer, Citation, Claim, Contract } from "../lib/types";
import { ISSUE, PATH, STATUS } from "../lib/words";
import { PortfolioTable } from "./PortfolioTable";

interface Props {
  answer: Answer;
  contracts: Contract[];
  selected: Citation | null;
  onCitation: (citation: Citation) => void;
  onClause: (clauseId: string) => void;
}

export function AnswerView({ answer, contracts, selected, onCitation, onClause }: Props) {
  const status = STATUS[answer.status];
  const check = answer.verification;
  const table = answer.portfolio?.plan && answer.portfolio.rows.length > 0 ? answer.portfolio : null;
  const rejected = check?.first_verdict && !check.first_verdict.accepted ? check.first_verdict : null;
  return (
    <article className="answer" aria-live="polite">
      <p className={`status ${status.tone}`}>{status.label}</p>
      {table && (
        <PortfolioTable portfolio={table} contracts={contracts} onCitation={onCitation} />
      )}
      {answer.answer && !table && <p className="answer-text">{answer.answer}</p>}
      {answer.missing_information && (
        <p className="missing">
          <strong>Not found:</strong> {answer.missing_information}
        </p>
      )}

      {answer.claims.length > 0 && !table && (
        <section>
          <h2>Evidence</h2>
          <ol className="claims">
            {answer.claims.map((claim, i) => (
              <li key={i}>
                {addsSomething(claim, answer.answer) && <p>{claim.text}</p>}
                {claim.citations.map((c, j) => (
                  <button
                    key={j}
                    type="button"
                    className="citation"
                    aria-pressed={selected?.clause_id === c.clause_id && selected.quote === c.quote}
                    onClick={() => onCitation(c)}
                  >
                    <q>{c.quote}</q>
                    <span className="source">
                      <code>
                        {contractOf(c.clause_id)} §{clauseLabel(c.clause_id)}
                      </code>
                      {answer.clause_headings[c.clause_id] && (
                        <span>{answer.clause_headings[c.clause_id]}</span>
                      )}
                    </span>
                  </button>
                ))}
              </li>
            ))}
          </ol>
        </section>
      )}

      {answer.closest_clauses.length > 0 && (
        <section>
          <h2>Closest clauses</h2>
          <ul className="closest">
            {answer.closest_clauses.map((id) => (
              <li key={id}>
                <button type="button" onClick={() => onClause(id)}>
                  <code>
                    {contractOf(id)} §{clauseLabel(id)}
                  </code>{" "}
                  {answer.clause_headings[id]}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {check && (
        <section className="how">
          <h2>How it got here</h2>
          <p>{PATH[check.path]}</p>
          {rejected && (
            <p>
              <strong>First answer rejected:</strong> {ISSUE[rejected.issue] ?? rejected.issue}.{" "}
              {rejected.reason}
            </p>
          )}
        </section>
      )}
      <p className="cost">
        {(answer.latency_ms / 1000).toFixed(1)} s · ${answer.cost_usd.toFixed(4)}
        {check && check.agent_turns > 0 && ` · ${check.agent_turns} agent turns`}
      </p>
    </article>
  );
}

/** A claim that repeats the answer or its own quote is not worth printing twice. */
function addsSomething(claim: Claim, answer: string): boolean {
  const plain = (s: string) => s.toLowerCase().replace(/[\s.]+/g, " ").trim();
  const text = plain(claim.text);
  return text !== plain(answer) && !claim.citations.some((c) => plain(c.quote) === text);
}
