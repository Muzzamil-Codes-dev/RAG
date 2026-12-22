import { answerAsText } from "../lib/copy";
import { registerTable } from "../lib/portfolio";
import type { Answer, Citation, Contract } from "../lib/types";
import { STATUS, trustNote, type Tone } from "../lib/words";
import { CopyButton } from "./CopyButton";
import { Icon, type IconName } from "./Icon";
import { PortfolioTable } from "./PortfolioTable";
import { ClauseLabel, Quotes } from "./Quotes";

const TONE_ICON: Record<Tone, IconName> = { good: "check", partial: "half", none: "search" };

interface Props {
  question: string;
  answer: Answer;
  contracts: Contract[];
  selected: Citation | null;
  onCitation: (citation: Citation) => void;
  onClause: (clauseId: string) => void;
  onAskAnother: () => void;
}

export function AnswerView(props: Props) {
  const { question, answer, contracts, selected, onCitation, onClause, onAskAnother } = props;
  const { label, tone } = STATUS[answer.status];
  const table = registerTable(answer);
  const trust = trustNote(answer);
  const nothing = answer.status === "insufficient_evidence";
  return (
    <article className="answer">
      <p className={`status ${tone}`}>
        <Icon name={TONE_ICON[tone]} />
        {label}
      </p>
      {table && <PortfolioTable portfolio={table} contracts={contracts} onCitation={onCitation} />}
      {answer.answer && !table && <p className="answer-text">{answer.answer}</p>}
      {answer.missing_information && (
        <p className={nothing ? "answer-text" : undefined}>
          {!nothing && <strong>Not found: </strong>}
          {answer.missing_information}
        </p>
      )}
      {trust && (
        <p className="trust">
          <Icon name={trust.checked ? "check" : "question"} />
          {trust.text}
        </p>
      )}

      {answer.claims.length > 0 && !table && (
        <Quotes answer={answer} contracts={contracts} selected={selected} onCitation={onCitation} />
      )}

      {answer.closest_clauses.length > 0 && (
        <section className="closest">
          <h3>These clauses come closest</h3>
          <ul>
            {answer.closest_clauses.map((id) => (
              <li key={id}>
                <button type="button" onClick={() => onClause(id)}>
                  <Icon name="page" />
                  <ClauseLabel id={id} heading={answer.clause_headings[id]} />
                </button>
              </li>
            ))}
          </ul>
          <p className="hint">
            Open one to read it on the page, or ask again using words the contract might use.
          </p>
        </section>
      )}

      <div className="answer-actions">
        {!nothing && <CopyButton text={answerAsText(question, answer, contracts)} />}
        <button type="button" className="soft-button" onClick={onAskAnother}>
          Ask another question
        </button>
      </div>
    </article>
  );
}
