import { answerAsText } from "../lib/copy";
import { registerTable } from "../lib/portfolio";
import type { Answer, Citation, Contract, FirstAnswer } from "../lib/types";
import { STATUS, trustNote, type Tone } from "../lib/words";
import { CopyButton } from "./CopyButton";
import { Icon, type IconName } from "./Icon";
import { PortfolioTable } from "./PortfolioTable";
import { ClauseLabel, Quotes } from "./Quotes";

const TONE_ICON: Record<Tone, IconName> = { good: "check", partial: "half", none: "search" };

interface Props {
  question: string;
  answer: FirstAnswer;
  /** The finished answer, or null while `answer` is still being checked. */
  result: Answer | null;
  contracts: Contract[];
  selected: Citation | null;
  onCitation: (citation: Citation) => void;
  onClause: (clauseId: string) => void;
  onAskAnother: () => void;
  onCheckAgain: () => void;
  onStop: () => void;
}

export function AnswerView(props: Props) {
  const { question, answer, result, contracts, selected, onCitation, onClause } = props;
  const { label, tone } = STATUS[answer.status];
  const table = result && registerTable(result);
  const trust = result && trustNote(result);
  const nothing = answer.status === "insufficient_evidence";
  return (
    <article className="answer">
      {result ? (
        <p className={`status ${tone}`}>
          <Icon name={TONE_ICON[tone]} />
          {label}
        </p>
      ) : (
        <p className="status checking">
          <i aria-hidden="true" />
          Still checking this
        </p>
      )}
      {table && <PortfolioTable portfolio={table} contracts={contracts} onCitation={onCitation} />}
      {answer.answer && !table && <p className="answer-text">{answer.answer}</p>}
      {answer.missing_information && (
        <p className={nothing ? "answer-text" : undefined}>
          {!nothing && <strong>Not found: </strong>}
          {answer.missing_information}
        </p>
      )}
      {!result && (
        <p className="trust">
          <Icon name="question" />
          Its quotes match the contract. I am making sure no other clause changes the answer.
        </p>
      )}
      {trust && (
        <p className="trust">
          <Icon name={trust.checked ? "check" : "question"} />
          {trust.text}
        </p>
      )}

      {result?.saved_at && (
        <p className="saved">
          I answered this before, so this is the saved answer.
          <button type="button" onClick={props.onCheckAgain}>
            Check again
          </button>
        </p>
      )}

      {answer.claims.length > 0 && !table && (
        <Quotes answer={answer} contracts={contracts} selected={selected} onCitation={onCitation} />
      )}

      {result && result.closest_clauses.length > 0 && (
        <section className="closest">
          <h3>These clauses come closest</h3>
          <ul>
            {result.closest_clauses.map((id) => (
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
        {result && !nothing && <CopyButton text={answerAsText(question, result, contracts)} />}
        <button
          type="button"
          className="soft-button"
          onClick={result ? props.onAskAnother : props.onStop}
        >
          {result ? "Ask another question" : "Stop"}
        </button>
      </div>
    </article>
  );
}
